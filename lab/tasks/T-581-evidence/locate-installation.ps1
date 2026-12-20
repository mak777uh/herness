$ErrorActionPreference='Stop'
$base='C:\Users\Admin\AppData\Local\Programs\DeepSeek Harness'
$out=Join-Path $PSScriptRoot 'installed-evidence'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$get=@'
const fs=require('node:fs');const path=require('node:path');const crypto=require('node:crypto');
let base=process.env.T581_INSTALL,out=process.env.T581_OUT;
const asar=path.join(base,'resources','app.asar');
const normal=(s)=>s.replace(/\\/g,'/');
const hash=(b)=>crypto.createHash('sha256').update(b).digest('hex');
const names=['package.json','dsh/package.json','dsh/apps/cli/package.json','dsh/node_modules/@deepseek-ai/dsh-cua-mcp/package.json','dsh/node_modules/@deepseek-ai/dsh-cua-windows/package.json','dsh/node_modules/@deepseek-ai/dsh-web-frontend/package.json','dsh/node_modules/@deepseek-ai/dsh-agent-preset/package.json'];
const found=[];
for(const rel of names){
 let p=path.join(base,'resources',rel);let real=p;
 if(rel.endsWith('package.json') && rel.startsWith('dsh/')) {const candidate=path.join(asar,rel);if(fs.existsSync(candidate)) {p=candidate;real=candidate;}}
 if(!fs.existsSync(p)){found.push({requested:rel,found:false});continue;}
 if(rel.startsWith('dsh/') && rel.includes('node_modules/') && !fs.existsSync(p)){continue;}
 const st=fs.statSync(p);if(!st.isFile() || st.size>100000){found.push({requested:rel,found:false});continue;}
 const b=fs.readFileSync(p);let data;try{data=JSON.parse(b.toString('utf8'));}catch(e){data={};}
 found.push({requested:rel,path:normal(p),found:true,bytes:b.length,version:data.version,name:data.name,sha256:hash(b),top_level_dependencies:data.dependencies,mtime:st.mtime.toISOString()});
}
const docs=[path.join(asar,'dsh/docs/user/guide'),path.join(asar,'dsh/docs/subsystems'),path.join(asar,'dsh/node_modules/@deepseek-ai')];
const listing=[];
for(const p of docs){try{listing.push({path:normal(p),names:fs.readdirSync(p).slice(0,150)});}catch(e){listing.push({path:normal(p),error:e.code});}}
fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify({runtime_process_versions:process.versions,found,listing},null,2));console.log(JSON.stringify({found,listing}));
'@
$node=Join-Path $base 'DeepSeek Harness.exe'
$si=[System.Diagnostics.ProcessStartInfo]::new($node)
foreach($a in @('-e',$get)){$si.ArgumentList.Add($a)}
$si.Environment['ELECTRON_RUN_AS_NODE']='1';$si.Environment['T581_INSTALL']=$base;$si.Environment['T581_OUT']=$out
$si.UseShellExecute=$false;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[System.Diagnostics.Process]::Start($si);$err=$p.StandardError.ReadToEndAsync();$text=$p.StandardOutput.ReadToEnd();$p.WaitForExit();[IO.File]::WriteAllText((Join-Path $out 'metadata.stdout.json'),$text);[IO.File]::WriteAllText((Join-Path $out 'metadata.stderr.log'),$err.Result)
"metadata exit=$($p.ExitCode)"; if($p.ExitCode -ne 0){Write-Output $err.Result;exit $p.ExitCode}
Get-Content -LiteralPath (Join-Path $out 'manifest.json') -Raw -Encoding utf8
