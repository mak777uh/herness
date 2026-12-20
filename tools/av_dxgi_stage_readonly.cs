// T-619 pure call-shape compatibility. [out] native COM interface output slots; no external pixel/image transfer.
using System;using System.Runtime.InteropServices;
public static class StageReadOnly619 {
 [DllImport("d3d11.dll",PreserveSig=true)] extern static int D3D11CreateDevice(IntPtr ad,uint driver,IntPtr sw,uint flags,IntPtr lev,uint n,uint sdk,out IntPtr dev,out IntPtr feature,out IntPtr ctx);
 [DllImport("dxgi.dll",PreserveSig=true,CharSet=CharSet.Unicode)] extern static int CreateDXGIFactory1(ref Guid iid,out IntPtr fact);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Enumerator(IntPtr self,uint index,out IntPtr val);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Duplicate(IntPtr self,IntPtr dev,out IntPtr dup);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Acquire(IntPtr self,uint ms,out IntPtr frame);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Info(IntPtr self,uint flags,out IntPtr data);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Release(IntPtr self);
 static IntPtr Vt(IntPtr self,int i){return Marshal.ReadIntPtr(Marshal.ReadIntPtr(self),i*IntPtr.Size);}
 static T D<T>(IntPtr self,int i)where T:class{return (T)(object)Marshal.GetDelegateForFunctionPointer(Vt(self,i),typeof(T));}
 static int W(int h,string where){Console.Out.WriteLine(where+" hr=0x"+h.ToString("X8"));Console.Out.Flush();return h;}
 static void Rel(IntPtr x){if(x!=IntPtr.Zero)Marshal.Release(x);}
 public static int Available(int wanted,uint acquireTimeoutMs){
  IntPtr dev=IntPtr.Zero,feature=IntPtr.Zero,ctx=IntPtr.Zero,factory=IntPtr.Zero,ad=IntPtr.Zero,output=IntPtr.Zero,dup=IntPtr.Zero,fr=IntPtr.Zero,infoloc=IntPtr.Zero;int h=-1;int acquired=0;var acq=(Acquire)null;var inf=(Info)null;var rel=(Release)null;
  Console.Out.WriteLine("D3D11 driver=HARDWARE, timeout_ms="+acquireTimeoutMs);Console.Out.Flush();
  try{h=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out dev,out feature,out ctx);W(h,"D3D11CreateDevice");if(h<0)return 10;
   var g=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");h=CreateDXGIFactory1(ref g,out factory);W(h,"CreateDXGIFactory1");if(h<0)return 11;
   var ae=D<Enumerator>(factory,12);int a=0;for(;a<12;a++){h=ae(factory,(uint)a,out ad);if(h<0){W(h,"adapter enumeration after "+a+" adapters");break;}int o=0;for(;o<16;o++){h=D<Enumerator>(ad,7)(ad,(uint)o,out output);if(h<0){W(h,"output enumeration after "+o+" outputs");break;}W(D<Duplicate>(output,22)(output,dev,out dup),"adapter="+a+",output="+o+",DuplicateOutput");if(dup!=IntPtr.Zero)break;Rel(output);output=IntPtr.Zero;}if(dup!=IntPtr.Zero)break;Rel(ad);ad=IntPtr.Zero;}if(dup==IntPtr.Zero){Console.Out.WriteLine("RESULT=HARDWARE_DUPLICATION_NO_OUTPUT_GRANTED");return 12;}
   Console.Out.WriteLine("RESULT=HARDWARE_DUPLICATION_INTERFACE_GRANTED");acq=D<Acquire>(dup,8);inf=D<Info>(dup,17);rel=D<Release>(dup,14);var acquireKeep=acq;var infoKeep=inf;var releaseKeep=rel;GC.KeepAlive(acquireKeep);GC.KeepAlive(infoKeep);GC.KeepAlive(releaseKeep);
   for(int i=0;i<wanted;i++){if(i%4==0)Console.Out.Flush();h=acq(dup,acquireTimeoutMs,out fr);if(h==unchecked((int)0x887a0027)){Console.Out.WriteLine("Frame "+i+" AcquireNextFrame hr=0x"+h.ToString("X8"));continue;}W(h,"Frame "+i+" AcquireNextFrame");if(h<0)return 13;h=inf(dup,0,out infoloc);W(h,"Frame "+i+" GetFrameInfo");if(h<0)return 14;uint ds=(uint)Marshal.ReadInt32(infoloc,20);uint ms=(uint)Marshal.ReadInt32(infoloc,32);Console.Out.WriteLine("Frame "+i+" dirty_buffer_bytes="+ds+" move_buffer_bytes="+ms+" last_present_counter="+Marshal.ReadInt64(infoloc,56));h=rel(dup);fr=IntPtr.Zero;W(h,"Frame "+i+" ReleaseFrame");if(h<0)return 15;acquired++;}return acquired==wanted?0:16;
  }catch(Exception ex){Console.Out.WriteLine("PROBE_EXCEPTION "+ex.GetType().Name+": "+ex.Message);Console.Out.WriteLine(ex.StackTrace);return 99;}finally{Rel(fr);Rel(infoloc);Rel(dup);Rel(output);Rel(ad);Rel(factory);Rel(ctx);Rel(dev);}
 }
}
