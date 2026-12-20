# T-619 bounded native metadata-only fallback probe, minimal no managed COM object wrappers before native calls.
# No pixel image read. Output traces identify the last successful API for debugging hardware/session availability.
param([int]$Frames=20)
$ErrorActionPreference='Stop'
[Console]::Write('probe-native-start-runner-'+[DateTime]::UtcNow.ToString('o')+[Environment]::NewLine)
[Console]::Out.Flush()
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;using System.Collections.Generic;using System.Diagnostics;
public static class NativeDxgiProbe619 {
 [DllImport("d3d11.dll",PreserveSig=true)] static extern int D3D11CreateDevice(IntPtr adapter,uint kind,IntPtr sw,uint flags,IntPtr levels,uint numLevels,uint sdk,out IntPtr dev,out IntPtr feature,out IntPtr ctx);
 [DllImport("dxgi.dll",PreserveSig=true,CharSet=CharSet.Unicode)] static extern int CreateDXGIFactory1(ref Guid iid,out IntPtr p);
 [DllImport("winmm.dll")] static extern uint timeBeginPeriod(uint ms);
 [DllImport("winmm.dll")] static extern uint timeEndPeriod(uint ms);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int EnumNext(IntPtr self,uint index,out IntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Duplicate(IntPtr self,IntPtr device,out IntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Next(IntPtr self,uint milliseconds,IntPtr frslot);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int ReadInfo(IntPtr self,uint x,out IntPtr info);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Release(IntPtr self);
 static IntPtr V(IntPtr o,int idx){return Marshal.ReadIntPtr(Marshal.ReadIntPtr(o),idx*IntPtr.Size);}
 static int Msg(int hr,string place){Console.Out.WriteLine("STEP "+place+" hr=0x"+hr.ToString("X8"));Console.Out.Flush();return hr;}
 static void Rel(IntPtr p){if(p!=IntPtr.Zero)Marshal.Release(p);}
 public static int Run(int n){
  IntPtr dev=IntPtr.Zero,ctrl=IntPtr.Zero,ctx2=IntPtr.Zero,fac=IntPtr.Zero,ad=IntPtr.Zero,output=IntPtr.Zero,dup=IntPtr.Zero,fr=IntPtr.Zero,inf=IntPtr.Zero;
  try{timeBeginPeriod(1);int h=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out dev,out ctrl,out ctx2);Msg(h,"D3D11CreateDevice hardware");if(h<0)return 1;ctrl=ctx2;
   Guid gid=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");h=CreateDXGIFactory1(ref gid,out fac);Msg(h,"CreateDXGIFactory1");if(h<0)return 1;
   var next=(EnumNext)Marshal.GetDelegateForFunctionPointer(V(fac,12),typeof(EnumNext));h=next(fac,0,out ad);Msg(h,"EnumAdapters1(index0)");if(h<0)return 1;
   var outn=(EnumNext)Marshal.GetDelegateForFunctionPointer(V(ad,7),typeof(EnumNext));int oi=0;IntPtr dupAttempt=IntPtr.Zero;
   for(;oi<8;oi++){IntPtr cand=IntPtr.Zero;h=outn(ad,(uint)oi,out cand);if(h<0)break;var dupf=(Duplicate)Marshal.GetDelegateForFunctionPointer(V(cand,22),typeof(Duplicate));h=dupf(cand,dev,out dupAttempt);Msg(h,"DuplicateOutput index"+oi);if(h>=0){dup=dupAttempt;output=cand;break;}if(cand!=IntPtr.Zero){Rel(cand);output=cand=IntPtr.Zero;}}
   if(dup==IntPtr.Zero){return 2;}
   Console.Out.WriteLine("FIRST_HARDWARE_DUPLICATION_SUCCESS");Console.Out.Flush();Console.Out.WriteLine("DUP_PTR="+dup.ToInt64()+" VTABLE_ENTRY_8=0x"+V(dup,8).ToInt64().ToString("X")+" ENTRY_14=0x"+V(dup,14).ToInt64().ToString("X")+" ENTRY_17=0x"+V(dup,17).ToInt64().ToString("X"));Console.Out.Flush();var nextFrame=(Next)Marshal.GetDelegateForFunctionPointer(V(dup,8),typeof(Next));Console.Out.WriteLine("ACQ_DELEGATE_ASSIGNED");Console.Out.Flush();var pinnext=System.Runtime.InteropServices.GCHandle.Alloc(nextFrame);var info=(ReadInfo)Marshal.GetDelegateForFunctionPointer(V(dup,17),typeof(ReadInfo));var rel=(Release)Marshal.GetDelegateForFunctionPointer(V(dup,14),typeof(Release));int done=0;int psmode=IntPtr.Size*8==64?512:384;for(int i=0;i<n;i++){IntPtr pfr=Marshal.AllocHGlobal(8);try{h=next(dup,10,pfr);fr=Marshal.ReadIntPtr(pfr);}finally{Marshal.FreeHGlobal(pfr);}if(i<3||h<0)Msg(h,"AcquireNextFrame "+i);if(h<0)return 3;h=info(dup,0,out inf);if(i<3||h<0)Msg(h,"GetFrameInfo "+i);if(h<0)return 4;Console.Out.WriteLine("FRAME "+i+" dirty_bytes="+Marshal.ReadInt32(inf,20)+" move_bytes="+Marshal.ReadInt32(inf,32));h=rel(dup);if(h<0){Msg(h,"ReleaseFrame");return 5;}fr=IntPtr.Zero;done++;Console.Out.Flush();}return done==n?0:6;
  }catch(Exception ex){Console.Error.WriteLine(ex.ToString());return 99;}finally{Rel(fr);Rel(inf);Rel(dup);Rel(output);Rel(ad);Rel(fac);Rel(ctrl);try{timeEndPeriod(1);}catch{}}
 }
}
'@
$rc=[NativeDxgiProbe619]::Run($Frames)
Write-Output "native_exit=$rc"
exit $rc
