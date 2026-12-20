# T-619 bounded hardware DXGI availability check, no images read/persisted. Do not claim performance or WGC fallback.
param([int]$Frames=20)
$ErrorActionPreference='Stop';$start=[DateTime]::UtcNow.ToString('o');[Console]::WriteLine('PROBE_START '+$start)
Add-Type -ReferencedAssemblies System.Windows.Forms,System.Drawing -TypeDefinition @'
using System;using System.Runtime.InteropServices;using System.Windows.Forms;
public static class DxgiStageReadOnly {
 [DllImport("d3d11.dll",PreserveSig=true)]extern static int D3D11CreateDevice(IntPtr ad,uint driver,IntPtr sw,uint flags,IntPtr lev,uint n,uint sdk,out IntPtr dev,out IntPtr feature,out IntPtr ctx);
 [DllImport("dxgi.dll",PreserveSig=true,CharSet=CharSet.Unicode)]extern static int CreateDXGIFactory1(ref Guid iid,out IntPtr fact);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Fnext(IntPtr self,uint index,out IntPtr val);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FDup(IntPtr self,IntPtr dev,out IntPtr dup);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FAcq(IntPtr self,uint ms,out IntPtr fr);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FInfo(IntPtr self,uint flags,out IntPtr info);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FRel(IntPtr self);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FText(IntPtr self,out IntPtr text);
 static T D<T>(IntPtr self,int n)where T:class{return (T)(object)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(Marshal.ReadIntPtr(self),n*IntPtr.Size),typeof(T));}
 static IntPtr lastFrameInfo=IntPtr.Zero;
 static object Text(IntPtr obj){try{var f=D<FText>(obj,7);IntPtr s;int hr=f(obj,out s);if(hr>=0&&s!=IntPtr.Zero){try{return Marshal.PtrToStringUni(s);}finally{Marshal.Release(s);}}else if(s!=IntPtr.Zero)Marshal.Release(s);}catch(Exception e){return e.Message;}return "No text";}
 public static int Run(int n){IntPtr dev=IntPtr.Zero,eff=IntPtr.Zero,ctx=IntPtr.Zero,fac=IntPtr.Zero,ad=IntPtr.Zero,op=IntPtr.Zero,dup=IntPtr.Zero,fr=IntPtr.Zero,info=IntPtr.Zero;int h=-1;bool held=false;int got=0;
  try{Console.Out.WriteLine("D3D11 driver=HARDWARE");h=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out dev,out eff,out ctx);Console.Out.WriteLine("D3D11CreateDevice hr=0x"+h.ToString("X8"));if(h<0)return 10;
   Guid g=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");h=CreateDXGIFactory1(ref g,out fac);Console.Out.WriteLine("CreateDXGIFactory1 hr=0x"+h.ToString("X8"));if(h<0)return 11;
   int a=0;for(;a<12;a++){IntPtr cand=ad;h=D<Fnext>(fac,12)(fac,(uint)a,out cand);ad=cand;if(h<0){Console.Out.WriteLine("adapter enumeration hr=0x"+h.ToString("X8"));break;}int i=0;for(;i<12;i++){op=IntPtr.Zero;IntPtr outputCtx=IntPtr.Zero;h=D<Fnext>(ad,7)(ad,(uint)i,out op);if(h<0){Console.Out.WriteLine("adapter="+a+" output_enumeration_hr=0x"+h.ToString("X8"));break;}IntPtr rep=IntPtr.Zero;IntPtr infoText=IntPtr.Zero;h=D<FText>(op,7)(op,out infoText);if(h>=0&&infoText!=IntPtr.Zero){Console.Out.WriteLine("output "+a+"/"+i+" name "+Marshal.PtrToStringUni(infoText));Marshal.Release(infoText);}else if(infoText!=IntPtr.Zero)Marshal.Release(infoText);
    h=D<FDup>(op,22)(op,dev,out dup);Console.Out.WriteLine("adapter="+a+" output="+i+" IDXGIOutput1.DuplicateOutput hr=0x"+h.ToString("X8"));if(h>=0)break;if(op!=IntPtr.Zero){Marshal.Release(op);op=IntPtr.Zero;}}
    if(dup!=IntPtr.Zero)break;if(ad!=IntPtr.Zero){Marshal.Release(ad);ad=IntPtr.Zero;}}
   if(dup==IntPtr.Zero){Console.Out.WriteLine("RESULT=HARDWARE_DUPLICATION_NO_OUTPUT_GRANTED");return 12;}
   Console.Out.WriteLine("RESULT=HARDWARE_DUPLICATION_INTERFACE_GRANTED");IntPtr infoMemory=Marshal.AllocHGlobal(IntPtr.Size==8?512:384);var acq=D<FAcq>(dup,8);var getinfo=D<FInfo>(dup,17);var release=D<FRel>(dup,14);
   // A visible own callback sink/WinForms message pump may be necessary for RDP/session graphics capture. Only a blank form, no external window pixels.
   try{for(int i=0;i<n;i++){if(i%4==0){Console.Out.WriteLine("ACQUIRE_PROGRESS "+i);Console.Out.Flush();Application.DoEvents();}h=acq(dup,1,out fr);if(h<0){Console.Out.WriteLine("Acquire "+i+" hr=0x"+h.ToString("X8"));if(h==unchecked((int)0x887a0027))continue;return 13;}held=true;h=getinfo(dup,0,out info);Console.Out.WriteLine("Frame "+i+" GetFrameInfo hr=0x"+h.ToString("X8"));if(h<0)return 14;Console.Out.WriteLine("Frame "+i+" dirty_bytes="+Marshal.ReadInt32(info,20)+" move_bytes="+Marshal.ReadInt32(info,32));h=release(dup);Console.Out.WriteLine("ReleaseFrame i="+i+" hr=0x"+h.ToString("X8"));held=false;fr=IntPtr.Zero;if(h<0)return 15;got++;Console.Out.Flush();}return got==n?0:16;}finally{Marshal.FreeHGlobal(infoMemory);}
  }catch(Exception e){Console.Out.WriteLine("PROBE_EXCEPTION "+e.GetType()+" "+e.Message);return 99;}finally{if(held&&dup!=IntPtr.Zero){try{D<FRel>(dup,14)(dup);}catch{}}foreach(IntPtr p in new[]{fr,info,dup,op,ad,fac,ctx,dev})if(p!=IntPtr.Zero)Marshal.Release(p);}
 }
}
'@
[Console]::Out.Flush();$rc=[DxgiStageReadOnly]::Run($Frames);[Console]::WriteLine("PROBE_END rc=$rc") ;[Console]::Out.Flush();exit $rc
