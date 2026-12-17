# G2 / E-0195 adjudication — M1 latency, 2026-12-17 01:19 MSK

Источники: T-178 result `reports/T-178-20261217/20261217-010024/result.json` (rough-10, temp 8792/8797, one run, n=10), T-180 result/evidence (adjudication; 16 evidence), T-175 breakdown/prereg E-0195. Sample n=10 one run — no statistical claim.

## Факты

- rough-10: **10/10 PASS**, все calls=1, секунды 4.4–14.4 — все >4с; функциональных FAIL нет.
- Медианы: provider **1892 мс**, host=total-provider **2641 мс**; enqueue 750.5, accept-run pre+post 1512.5, room 284.5.
- E-0195 (provider-bound: provider ≥60% total OR ≥2500мс): **4/10** — #2 8184ms (58.4%), #3 4256 (63.0%), #4 2840 (51.6%), #10 2620 (52.2%); **6/10 host+provider** — provider 1468–1908ms, host 2398–4375ms.
- Per-case host (total-provider): 2616, 5827, 2501, 2666, 2436, 2923, 2789, 2575, 4375, 2398 ms.

## Решение lead

1. **M1 ≤4с warm — NOT MET.** G2 не закрывается; релизный/стабильный гейт не получает G2 PASS.
2. **E-0195 не даёт полный provider-bound вывод**: только 4/10; для остальных 6/10 нужна отдельная host-работа. Нельзя объявлять «provider-bound» всю M1.
3. Продолжаем **T-182** (herness-dev): минимальное безопасное host-only сокращение для 6/10; проверка на тех же rough-кейсах temp/lock; если безопасного выигрыша нет — зафиксировать честный предел и вернуться к решению (owner/lead) о G2/ограничении.
4. До этого **никакого stable/G2 PASS**; rough-10 PASS — функциональный факт, не закрытие M1.

## Ограничения

Один прогон n=10, без повторов/статистики; latency зависит от провайдера и внешней нагрузки; T-180 не менял код; T-175 preflight fix уже применён. Весь G2-вывод — только по E-0195 и представленным evidence.

## Обновление 02:01 (после T-185/T-186)

- T-185 (warm preflight token) — PARTIAL; temp 4 rough cases: preflight median **545→241.5ms**, pre+post **1446→899ms**; seconds 4.6/5.3/6.4/4.6 → 3.7/3.6/3.9/4.7 (3/4 ≤4с; #4 provider 2820ms provider-bound). M1 overall NOT MET.
- T-186 rough-10 (current 162eca2) — **9/10 PASS**, 1 FAIL `r-missing-file` (BUG-022 P2 OPEN, calls 3, blocked/clarify); seconds 4.0/7.4/3.4/3.8/4.0/4.1/3.9/8.2/11.6/5.0 (median **4.05**; **5/10 ≤4с**); provider median 2078; **3/10 provider-bound** this run. T-178: 10/10 pass, median 5.3, 0/10 ≤4с.
- Host improvements are real (enqueue 750→565, pre+post 1512→909, room 284→236), but M1 ≤4с warm all-cases is still NOT MET and BUG-022 blocks M2; E-0195 remains not a blank check for provider-bound. Do not close G2/release.

## Обновление 02:25 (T-189)

- T-189 (in-process stream start) — PASS; same 4 rough cases: 4/4 PASS/calls=1; seconds 4.2/4.1/3.5/4.8 → 3.5/3.2/3.5/3.6 (4/4 ≤4с); stream_start 153.5→40.5 ms; first_feedback 143→31.5 ms; pre+post 942.5→767.5 ms. Provider also lower (variance, not normalized) — no statistical claim.
- M1 overall **NOT MET** until rough-10 rerun (T-190 active); G2 E-0195 unchanged; CI c2e1f54 pending; T-188 E-0196 sensitivity fix a3dfd57.

## Обновление 02:42 (T-190)

- T-190 rough-10 current c2e1f54 — **9/10 PASS**, row9 r-missing rubric accepted 1/1; seconds 8.3/13.2/7.0/8.4/7.3/7.5/8.0/7.4/11.1/9.9 → median **8.15**, **0/10 ≤4с**; provider median 2178, 4/10 provider-bound; host phases inflated: enq 565→1700.5, room 236→1008, pre+post 909.5→2361; provider median similar 2078→2178; T-189 same native-stream code earlier 3.2–3.6s / enq~511 / room~200. **OPT-022 P1 OPEN: host-wide load, not attributable to c2e1f54; retest under idle (T-192).**
- CI c2e1f54 success; 5e65e55 (T-190) success; M1 overall NOT MET; G2 E-0195 unchanged.

## Обновление 02:49 (T-192 idle retest)

- T-192 idle/lock-free rough-10 current 5e65e55 (same code as c2e1f54): **9/10 PASS**, row9 rubric accepted, **0/10 ≤4с**, median **7.65**; enq 1600.5, room 1075.5, pre+post 1767, provider median 1934, 3/10 provider-bound. T-186 pre-T-189: median 4.05, 5/10≤4, enq 565, room 236, pre+post 909.5. T-189 after 4 cases 3.5–3.6.
- Idle retest refutes simple host-wide load explanation; **T-193 A/B** (pre-T-189 vs current) required to determine whether T-189 native-stream is a regression; OPT-022 OPEN; M1 NOT MET.

## Обновление 03:13 (T-193/E2E 03:07)

- T-193 controlled ABAB (baseline 60992dc vs current 5e65e55, same 4 rough cases ×2): baseline 8/8 PASS median 4.3 (2/8≤4); current 8/8 PASS median 4.25 (2/8≤4); current pre+post 874 vs 973 ms, ff 38.5 vs 146.5 ms. **T-189 regression NOT confirmed; keep T-189.** OPT-022 intermittent ambient still OPEN.
- E2E hourly 03:07 (fresh temp headless, stamp 20261217-030738): 3/3 PASS but привеь 9.9с, стих 10.3с, count 17.1с — slow again; M1 PARTIAL/M2 PASS; OPT-022; T-194 investigating fresh-vs-warm phases. M1 remains NOT MET.

## Обновление 03:23 (T-194)

- Fresh vs already-warm (one fresh temp, same 3 cases ×2, boot 4.66с normal, 6/6 PASS): fresh привеь 3.8с (prov 2156, enq 566, room 142, pre+post 717), стих 5.7с (prov 4012), count 16.7с (4 calls, prov 11472, room 3425, pre+post 940); already-warm 5.7 / 7.7 / 17.5 (count 4 calls, prov 12108) — warm не улучшает count; stream_start 37–56ms, first_feedback 29–44ms normal; 5/6 provider-bound.
- Hourly 03:07 boot 10.1s; host phases 2–4× normal => ambient host load (OPT-022); count provider/tool-loop-bound fresh+warm (OPT-023). No safe code fix found; T-195 active on OPT-023; M1 NOT MET; G2 E-0195 unchanged.
