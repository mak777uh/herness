"""net — командная строка выхода в сеть для агента: search, open, links, follow.

Зачем своя, если есть `hs fetch` и `hs browser` (ADR-0054):

* `fetch` берёт ОДИН адрес и не помнит, откуда он взялся; агенту нужна сессия:
  нашёл → открыл → перешёл по ссылке с этой страницы;
* `browser` поднимает Chrome и решает капчу, но это секунды и мегабайты; для
  обычного чтения он лишний вес (ADR-0032).

Из первых принципов, что делает её «для агентов»:

1. **Номера вместо адресов.** Агент получает `1, 2, 3…` и говорит `open 3`.
   Это дешевле по токенам и не даёт уйти на произвольный адрес — только на тот,
   что реально был в выдаче или на странице.
2. **Текст, а не разметка.** HTML в 10–50 раз дороже и содержит мусор.
3. **Бюджет и явная обрезка.** `обрезано: да` в ответе, а не тихое усечение.
4. **Отказ с кодом, а не пустой список.** Пустой результат выглядит как «ничего не
   нашлось» и врёт; капча и блок — это UNKNOWN, а не «нет результатов».

Поиск: DuckDuckGo HTML. Замер 08.11.2026 показал, что Google с `udm=14` и `gbv=1`
отдаёт JS-заглушку (`enablejs`) без выдачи, а DDG HTML — 10 результатов за ~1,4 с
на двух языках. Поэтому поиск через DDG, и это записано в ADR-0054.

    python bin/net.py search "rust async runtime"
    python bin/net.py open 3
    python bin/net.py open https://example.com
    python bin/net.py links
    python bin/net.py follow 2
"""

from __future__ import annotations

import argparse
import ctypes
import html as htmlmod
import json
import os
import pathlib
import platform
import re
import ssl
import sys
import time
import urllib.parse

# Импорт политики не должен оставлять __pycache__ вне runs/net: барьер ниже
# разрешает запись только туда, а кэш байткода — тоже запись в репозиторий.
sys.dont_write_bytecode = True

import net_policy

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:
    from core import net_security
except ModuleNotFoundError:
    # Isolated legacy tests copy only bin/net.py + net_policy.py; the pinned
    # adapter is loaded lazily when fetch/namespace is actually used.
    net_security = None


def _net_security():
    global net_security
    if net_security is None:
        from core import net_security as loaded
        net_security = loaded
    return net_security

STATE = ROOT / "runs" / "net"
SESSION = STATE / "session.json"
JOURNAL = STATE / "net.jsonl"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

DEFAULT_MAX_BYTES = 200_000
DEFAULT_TIMEOUT = 20


class NetError(Exception):
    """Отказ с кодом: агент должен видеть причину, а не пустой список."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# --- Барьер записи внешнего помощника (NET-FS-WRITE-BARRIER-R1) -------------
#
# net.py разбирает чужой HTML. Если разбор ошибётся, процесс не должен уметь
# писать в комнату/репозиторий: Landlock оставляет запись только в runs/net,
# downstream-состоянии (session.json, журнал). Чтение и сеть этот барьер не
# ограничивает; сеть по-прежнему только через объявленный мост.
#
# Файлы состояния открываются ДО барьера. На /mnt/c (9p/drvfs в WSL) Landlock
# не узнаёт уже существующие inode и запрещает открывать их на запись даже
# внутри runs/net, а открытый до барьера fd писать можно (проверено пробой).
# Барьер от этого не слабеет: новых путей запись не получает, а журнал и
# сессия — те же два файла downstream-состояния.
#
# ABI < 3 не умеет TRUNCATE, поэтому не считается барьером: отказ до сети,
# а не тихий запуск без ограничения. Windows закрыт low-IL лаунчером (C-0330),
# Landlock там нет и не эмулируется.
LANDLOCK_REQUIRED_ABI = 3
LANDLOCK_RULE_PATH_BENEATH = 1
LANDLOCK_CREATE_RULESET_VERSION = 1
LANDLOCK_WRITE_RIGHTS = (
    (1 << 1)    # WRITE_FILE
    | (1 << 4)  # REMOVE_DIR
    | (1 << 5)  # REMOVE_FILE
    | (1 << 6)  # MAKE_CHAR
    | (1 << 7)  # MAKE_DIR
    | (1 << 8)  # MAKE_REG
    | (1 << 9)  # MAKE_SOCK
    | (1 << 10)  # MAKE_FIFO
    | (1 << 11)  # MAKE_BLOCK
    | (1 << 12)  # MAKE_SYM
    | (1 << 13)  # REFER (ABI 2+)
    | (1 << 14)  # TRUNCATE (ABI 3+)
)
_LANDLOCK_SYSCALLS = {
    "x86_64": (444, 445, 446),
    "amd64": (444, 445, 446),
    "aarch64": (444, 445, 446),
    "arm64": (444, 445, 446),
}
_FS_SANDBOXED = False
_STATE_FDS: dict[str, int] = {}


class _RulesetAttr(ctypes.Structure):
    _layout_ = "ms"
    _fields_ = [("handled_access_fs", ctypes.c_uint64)]


class _PathBeneathAttr(ctypes.Structure):
    _layout_ = "ms"
    _pack_ = 1
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


def _landlock_abi(libc) -> int:
    create = _LANDLOCK_SYSCALLS[platform.machine().lower()][0]
    abi = libc.syscall(ctypes.c_long(create), None, ctypes.c_size_t(0),
                       ctypes.c_uint32(LANDLOCK_CREATE_RULESET_VERSION))
    if abi < 0:
        raise NetError("fs-sandbox", f"Landlock недоступен: errno {ctypes.get_errno()}")
    return int(abi)


def apply_fs_sandbox(state: pathlib.Path = STATE) -> None:
    """Разрешить запись только внутри state (runs/net); иначе — отказ.

    Вызывается до разбора запроса и до сети. Барьер ставится один раз на процесс;
    после `landlock_restrict_self` снять его нельзя (no_new_privs).
    """
    global _FS_SANDBOXED
    if _FS_SANDBOXED or not sys.platform.startswith("linux"):
        return
    machine = platform.machine().lower()
    numbers = _LANDLOCK_SYSCALLS.get(machine)
    if numbers is None:
        raise NetError("fs-sandbox",
                       f"нет номеров Landlock для архитектуры {machine}: запись не ограничена")
    create, add, restrict = numbers
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                           ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int

    abi = _landlock_abi(libc)
    if abi < LANDLOCK_REQUIRED_ABI:
        raise NetError("fs-sandbox",
                       f"Landlock ABI {abi} < {LANDLOCK_REQUIRED_ABI}: запись внешнего не ограничена")

    state.mkdir(parents=True, exist_ok=True)
    attr = _RulesetAttr(LANDLOCK_WRITE_RIGHTS)
    ruleset = libc.syscall(ctypes.c_long(create), ctypes.byref(attr),
                           ctypes.c_size_t(ctypes.sizeof(attr)), ctypes.c_uint32(0))
    if ruleset < 0:
        raise NetError("fs-sandbox", f"Landlock ruleset: errno {ctypes.get_errno()}")
    try:
        parent = os.open(str(state), os.O_PATH | os.O_CLOEXEC)
        try:
            rule = _PathBeneathAttr(LANDLOCK_WRITE_RIGHTS, parent)
            if libc.syscall(ctypes.c_long(add), ctypes.c_int(ruleset),
                            ctypes.c_uint32(LANDLOCK_RULE_PATH_BENEATH),
                            ctypes.byref(rule), ctypes.c_uint32(0)) != 0:
                raise NetError("fs-sandbox",
                               f"Landlock add_rule {state}: errno {ctypes.get_errno()}")
        finally:
            os.close(parent)
        if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
            raise NetError("fs-sandbox", f"no_new_privs: errno {ctypes.get_errno()}")
        if libc.syscall(ctypes.c_long(restrict), ctypes.c_int(ruleset),
                        ctypes.c_uint32(0)) != 0:
            raise NetError("fs-sandbox", f"Landlock restrict_self: errno {ctypes.get_errno()}")
    finally:
        os.close(ruleset)
    _FS_SANDBOXED = True


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def prepare_state() -> None:
    """Открыть журнал и сессию до барьера (9p: Landlock не пускает открытие).

    Вызывается до `apply_fs_sandbox` и до сети. Если открыть не удалось —
    отказ: без журнала и сессии помощник не должен ходить в сеть.
    """
    if _STATE_FDS:
        return
    flags = (getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOINHERIT", 0)
             | getattr(os, "O_BINARY", 0))
    STATE.mkdir(parents=True, exist_ok=True)
    journal_fd = os.open(
        JOURNAL, os.O_WRONLY | os.O_APPEND | os.O_CREAT | flags, 0o644)
    try:
        session_fd = os.open(SESSION, os.O_RDWR | os.O_CREAT | flags, 0o644)
    except OSError:
        os.close(journal_fd)
        raise
    _STATE_FDS["journal"] = journal_fd
    _STATE_FDS["session"] = session_fd


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        view = view[written:]


def journal(event: dict) -> None:
    """Журнал переходов: адрес, код, байты, время. Содержимое не пишем."""
    line = json.dumps({"at": now(), **event}, ensure_ascii=False) + "\n"
    fd = _STATE_FDS.get("journal")
    if fd is not None:
        _write_all(fd, line.encode("utf-8"))
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with JOURNAL.open("a", encoding="utf-8") as handle:
        handle.write(line)


def load_session() -> dict:
    if not SESSION.exists():
        return {"results": [], "links": [], "page": None}
    try:
        return json.loads(SESSION.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"results": [], "links": [], "page": None}


def save_session(session: dict) -> None:
    text = json.dumps(session, ensure_ascii=False, indent=1) + "\n"
    fd = _STATE_FDS.get("session")
    if fd is not None:
        # Переписать через уже открытый fd: на 9p повторное открытие пути
        # после барьера запрещено, а запись в существующий fd — нет.
        os.lseek(fd, 0, os.SEEK_SET)
        os.ftruncate(fd, 0)
        _write_all(fd, text.encode("utf-8"))
        return
    STATE.mkdir(parents=True, exist_ok=True)
    SESSION.write_text(text, encoding="utf-8")


def normalize_url(url: str) -> str:
    """Привести адрес к виду, который принимает urllib.

    Две вещи, обе проверены на Википедии 08.11.2026:
      * путь с кириллицей кодируется в percent-форму (иначе UnicodeEncodeError);
      * домен с кириллицей переводится в punycode (иначе DNS не найдёт его).
    """
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    netloc = host
    if parts.port:
        netloc = f"{host}:{parts.port}"
    path = urllib.parse.quote(parts.path, safe="/%:@&=+$,;~()!*'")
    query = urllib.parse.quote(parts.query, safe="=&%:@+$,;~()!*'/")
    return urllib.parse.urlunsplit((parts.scheme, netloc, path, query, ""))


def fetch(url: str, max_bytes: int, timeout: int, form: dict | None = None) -> tuple[str, int, bool]:
    """Забрать страницу. Возвращает (текст, размер, обрезано ли).

    Кириллица в адресе кодируется в percent-форму: urllib требует ASCII в
    строке запроса, и без этого «Википедия» падала с UnicodeEncodeError.
    Кириллический домен дополнительно переводится в punycode.
    """
    url = normalize_url(url)
    security = _net_security()
    max_bytes = security.clamp_max_bytes(max_bytes)
    # T-395/N-01: resolve once through policy, connect only to the verified IP
    # with original Host/SNI, verify the actual peer, and re-check every redirect.
    try:
        result = security.fetch_pinned(
            url, check_url=lambda candidate: net_policy.check_url(candidate),
            max_bytes=max_bytes, timeout=timeout, form=form, user_agent=UA,
        )
    except net_policy.Refused as refusal:
        raise NetError("refused", f"{refusal.code}: {refusal.why}") from refusal
    except security.NetSecurityError as error:
        raise NetError(error.code, error.message) from error
    except (TimeoutError, OSError) as error:
        raise NetError("timeout", f"таймаут {timeout} с на {url}") from error
    if result.status >= 400:
        raise NetError("http", f"HTTP {result.status} на {url}")
    return result.text, result.bytes_read, result.truncated


def strip_html(page: str) -> str:
    """Читаемый текст: убрать скрипты, стили и разметку."""
    page = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", page)
    page = re.sub(r"(?is)<!--.*?-->", " ", page)
    page = re.sub(r"(?i)<br\s*/?>", "\n", page)
    page = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|section|article)>", "\n", page)
    page = re.sub(r"<[^>]+>", " ", page)
    page = htmlmod.unescape(page)
    page = re.sub(r"[ \t\u00a0]+", " ", page)
    page = re.sub(r"\n\s*\n\s*\n+", "\n\n", page)
    return page.strip()


def page_title(page: str) -> str:
    match = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    return htmlmod.unescape(re.sub(r"\s+", " ", match.group(1))).strip() if match else ""


def parse_ddg(page: str) -> list[dict]:
    """Разобрать выдачу DuckDuckGo HTML.

    Отрицательный контроль: страница с капчей не содержит `result__a`, поэтому
    даёт пустой список — и вызывающий код обязан превратить это в отказ, а не
    в «ничего не нашлось».
    """
    results = []
    for match in re.finditer(
        r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        page, re.S,
    ):
        href, title = match.group(1), match.group(2)
        clean_title = htmlmod.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        real = parsed.get("uddg", [href])[0]
        if not clean_title or not real.startswith("http"):
            continue
        results.append({"title": clean_title, "url": real})
    return results


# Служебные пути, которые не ведут к содержанию. Агент платит за них токенами,
# а переходит по ним впустую: «Sign in», «Copilot», «Pricing» на каждой странице.
NOISE = (
    "/login", "/signup", "/signin", "/register", "/pricing", "/features/",
    "/enterprise", "/security", "/marketplace", "/topics", "/collections",
    "/sponsors", "/about", "/contact", "/legal", "/privacy", "/terms",
    "/settings", "/notifications", "/explore", "/trending", "/solutions",
    "/platform", "/resources", "/customers", "/careers", "/blog",
)

# Метки, которые тоже не содержание: навигация и призывы.
NOISE_LABELS = {
    "sign in", "sign up", "log in", "login", "register", "pricing", "about",
    "contact", "careers", "blog", "privacy", "terms", "security", "enterprise",
    "copilot", "actions", "codespaces", "issues", "pull requests", "marketplace",
    "explore", "topics", "collections", "sponsors", "settings", "notifications",
    "skip to content", "navigation menu", "github", "home", "search",
}


def is_noise(url: str, label: str) -> bool:
    """Служебная ли ссылка: навигация сайта, а не содержание.

    Порог намеренно мягкий: лучше показать лишнюю ссылку, чем спрятать нужную.
    Отбрасываем только явное — известные разделы сайта и подписи-призывы.
    """
    low = label.strip().lower()
    if low in NOISE_LABELS:
        return True
    path = urllib.parse.urlparse(url).path.lower()
    if path in ("", "/"):
        return True
    return any(path == item or path.startswith(item) for item in NOISE)


def content_region(page: str) -> str:
    """Вырезать основное содержимое страницы, если разметка его помечает.

    Замер 08.11.2026: на Википедии и GitHub ссылки со всей страницы — это меню
    и подвал («Заглавная», «Содержание», «Sign in»), а не содержание. Агент
    платит за них токенами и переходит впустую.

    Берём ОТ НАЧАЛА контейнера до конца страницы, а не до закрывающего тега:
    страница обрезана по бюджету, закрывающего тега может не быть вовсе, и
    поиск пары молча не срабатывал (Википедия: <main> на позиции 62 247, а
    регулярка до </main> не находила ничего).
    """
    for marker in (
        'id="mw-parser-output"',
        'id="mw-content-text"',
        "<main",
        "<article",
        'id="content"',
    ):
        at = page.find(marker)
        if at > 0:
            tail = page[at:]
            if len(tail) > 2000:
                return tail
    return page


def parse_links(page: str, base: str) -> list[dict]:
    """Ссылки страницы: только http(s), абсолютные, без повторов и служебных.

    Сначала пробуем содержимое; если оттуда набралось меньше трёх ссылок —
    берём всю страницу, чтобы не потерять навигацию по главам и статьям.
    """
    region = content_region(page)
    links = _links_from(region, base)
    if len(links) < 3 and region is not page:
        links = _links_from(page, base)
    return links


def _links_from(page: str, base: str) -> list[dict]:
    seen: set[str] = set()
    links: list[dict] = []
    for match in re.finditer(r'<a[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
        href, text = match.group(1), match.group(2)
        absolute = urllib.parse.urljoin(base, htmlmod.unescape(href))
        if not absolute.startswith(("http://", "https://")):
            continue
        if absolute in seen:
            continue
        seen.add(absolute)
        label = htmlmod.unescape(re.sub(r"<[^>]+>", " ", text))
        label = re.sub(r"\s+", " ", label).strip()
        if is_noise(absolute, label):
            continue
        links.append({"title": label[:120] or absolute, "url": absolute})
    return links


def cmd_search(args) -> int:
    query = " ".join(args.query) if isinstance(args.query, list) else args.query
    text, size, truncated = fetch("https://html.duckduckgo.com/html/",
                                  args.max_bytes, args.timeout, form={"q": query})
    results = parse_ddg(text)
    journal({"cmd": "search", "query": query, "bytes": size, "found": len(results)})
    if not results:
        # Пустой список — это не «ничего не нашлось»: DDG мог отдать капчу.
        raise NetError("no-results",
                       "DuckDuckGo не вернул результатов (возможна капча или блок)")
    session = load_session()
    session["results"] = results
    save_session(session)
    print(f"найдено: {len(results)}{' (обрезано)' if truncated else ''}")
    for i, item in enumerate(results, 1):
        print(f"{i}. {item['title']}")
        print(f"   {item['url']}")
    return 0


def open_url(url: str, args, session: dict) -> int:
    page, size, truncated = fetch(url, args.max_bytes, args.timeout)
    text = strip_html(page)
    title = page_title(page)
    links = parse_links(page, url)
    journal({"cmd": "open", "url": url, "bytes": size, "truncated": truncated,
             "links": len(links)})
    session["page"] = {"url": url, "title": title}
    session["links"] = links
    save_session(session)
    print(f"страница: {title or '(без заголовка)'}")
    print(f"адрес: {url}")
    print(f"байт: {size}{'  обрезано: да' if truncated else ''}")
    print(f"ссылок: {len(links)}")
    print()
    limit = args.chars
    print(text[:limit])
    if len(text) > limit:
        print(f"\n[текст обрезан: показано {limit} из {len(text)} символов]")
    return 0


def cmd_open(args) -> int:
    session = load_session()
    target = args.target.strip()
    if target.isdigit():
        index = int(target)
        pool = session.get("results") or session.get("links") or []
        if not pool:
            raise NetError("no-list", "нечего открывать: сначала search или links")
        if not 1 <= index <= len(pool):
            raise NetError("bad-index", f"номер {index} вне списка (1..{len(pool)})")
        return open_url(pool[index - 1]["url"], args, session)
    if not target.startswith(("http://", "https://")):
        raise NetError("bad-url", f"адрес должен начинаться с http(s): {target}")
    return open_url(target, args, session)


def cmd_links(args) -> int:
    session = load_session()
    page = session.get("page")
    links = session.get("links") or []
    if not page:
        raise NetError("no-page", "страница не открыта: сначала open")
    if not links:
        raise NetError("no-links", f"на странице нет ссылок: {page.get('url')}")
    journal({"cmd": "links", "url": page.get("url"), "count": len(links)})
    print(f"страница: {page.get('title') or page.get('url')}")
    for i, item in enumerate(links[: args.limit], 1):
        print(f"{i}. {item['title'][:80]}")
        print(f"   {item['url']}")
    if len(links) > args.limit:
        print(f"... ещё {len(links) - args.limit} (--limit чтобы показать больше)")
    return 0


def cmd_follow(args) -> int:
    session = load_session()
    links = session.get("links") or []
    if not links:
        raise NetError("no-links", "нет ссылок: сначала open страницы")
    index = args.number
    if not 1 <= index <= len(links):
        raise NetError("bad-index", f"номер {index} вне списка (1..{len(links)})")
    return open_url(links[index - 1]["url"], args, session)


def main(argv: list[str]) -> int:
    global STATE, SESSION, JOURNAL
    parser = argparse.ArgumentParser(description="выход в сеть для агента")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
        p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
        p.add_argument("--chars", type=int, default=6000)
        p.add_argument("--json", action="store_true")
        p.add_argument("--run-id", default=None, help="T-395: explicit run namespace")
        p.add_argument("--cell-id", default=None, help="T-395: explicit cell namespace")

    # Запрос приходит строкой: из комнаты мост передаёт «search rust async runtime»
    # без кавычек, и argparse иначе разбил бы его на три аргумента. Склеиваем
    # остаток в один запрос — агенту не нужно помнить про кавычки.
    search = sub.add_parser("search", help="поиск через DuckDuckGo HTML")
    search.add_argument("query", nargs="+", help="слова запроса")
    common(search)

    open_p = sub.add_parser("open", help="открыть страницу по номеру или адресу")
    open_p.add_argument("target")
    common(open_p)

    links = sub.add_parser("links", help="ссылки текущей страницы")
    links.add_argument("--limit", type=int, default=20)
    common(links)

    follow = sub.add_parser("follow", help="перейти по ссылке с текущей страницы")
    follow.add_argument("number", type=int)
    common(follow)

    args = parser.parse_args(argv)
    run_hint = args.run_id or os.environ.get("HERNESS_RUN_ID")
    cell_hint = args.cell_id or os.environ.get("HERNESS_CELL_ID")
    if run_hint or cell_hint:
        try:
            security = _net_security()
            run_id, cell_id = security.resolve_namespace_identity(run_hint, cell_hint)
            namespace = security.session_namespace(STATE, run_id, cell_id)
        except Exception as error:
            if not hasattr(error, "code"):
                raise
            print(f"ОТКАЗ namespace: {error.code}: {error.message}", file=sys.stderr)
            return 3
        STATE = namespace["root"]
        SESSION = namespace["session"]
        JOURNAL = namespace["journal"]
    handlers = {"search": cmd_search, "open": cmd_open,
                "links": cmd_links, "follow": cmd_follow}
    try:
        # Состояние открывается до барьера: на 9p Landlock не пропускает
        # открытие существующих файлов, но уже открытый fd писать можно.
        prepare_state()
    except OSError as error:
        print(f"ОТКАЗ state: не удалось открыть состояние: {error}",
              file=sys.stderr)
        return 3
    try:
        # До разбора запроса и до сети: ошибка разбора чужого HTML не должна
        # уметь писать в комнату/репозиторий (NET-FS-WRITE-BARRIER-R1).
        apply_fs_sandbox(STATE)
        return handlers[args.cmd](args)
    except NetError as error:
        try:
            journal({"cmd": args.cmd, "error": error.code, "message": error.message})
        except OSError as journal_error:
            print(f"журнал не записан: {journal_error}", file=sys.stderr)
        if getattr(args, "json", False):
            print(json.dumps({"error": error.code, "message": error.message},
                             ensure_ascii=False))
        else:
            print(f"ОТКАЗ {error.code}: {error.message}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
