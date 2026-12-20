// T-619 pure interop self-test; no hardware capture. Uses fake vtables in unmanaged memory only.
using System;using System.Runtime.InteropServices;
public static class ProbeCallSelfTest {
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int F(IntPtr self,uint timeout,out IntPtr frame);
 static void Put(IntPtr dst,int i,IntPtr fn){Marshal.WriteIntPtr(dst,i*IntPtr.Size,fn);}
 public static int Run(){IntPtr vt=Marshal.AllocHGlobal(4*IntPtr.Size),obj=Marshal.AllocHGlobal(2*IntPtr.Size),fake=Marshal.AllocHGlobal(8),sentinel=Marshal.AllocHGlobal(8);F c=Mock;IntPtr p=Marshal.GetFunctionPointerForDelegate(c);Put(vt,0,p);Put(vt,1,p);Put(vt,2,p);Put(vt,3,p);Put(obj,0,vt);IntPtr v=Marshal.ReadIntPtr(Marshal.ReadIntPtr(obj),1*IntPtr.Size);F f=(F)Marshal.GetDelegateForFunctionPointer(v,typeof(F));int ok=0;IntPtr result=IntPtr.Zero;try{ok=f(obj,123,out result);Console.WriteLine("DELEGATE_INVOKE_SELF_TEST="+ok+" ARG="+second+" GOT="+result.ToInt64()+" EXPECT="+fake.ToInt64()+" MODE="+mockMode+" ALIAS="+sentinel.ToInt64());return ok==4321&&second==123&&result==fake&&mockMode==9?0:3;}finally{Marshal.FreeHGlobal(vt);Marshal.FreeHGlobal(obj);Marshal.FreeHGlobal(fake);Marshal.FreeHGlobal(sentinel);}}
 static uint second=0;static int mockMode=9;static int Mock(IntPtr self,uint a,out IntPtr p){second=a;p=mockMode==9?new IntPtr(99123):IntPtr.Zero;return 4321;}
}
