// T-619 independent hardware availability trace only; no textures read back, pixels persisted, or external window enumeration.
using System;using System.Runtime.InteropServices;
public static class Trace619 {
 [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr a,uint driver,IntPtr sw,uint flags,IntPtr levels,uint num,uint sdk,out IntPtr d,out IntPtr f,out IntPtr c);
 [DllImport("dxgi.dll",CharSet=CharSet.Unicode)] static extern int CreateDXGIFactory1(ref Guid iid,out IntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Enum(IntPtr p,uint idx,out IntPtr x);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Dup(IntPtr p,IntPtr dev,out IntPtr x);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Acq(IntPtr p,uint ms,out IntPtr x);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Rel(IntPtr p);
 static T Get<T>(IntPtr o,int idx)where T:class{return (T)(object)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(Marshal.ReadIntPtr(o),idx*IntPtr.Size),typeof(T));}
 static void R(IntPtr p){if(p!=IntPtr.Zero)Marshal.Release(p);}
 public static int Run(int count){IntPtr dev=IntPtr.Zero,feat=IntPtr.Zero,ctx=IntPtr.Zero,factory=IntPtr.Zero,ad=IntPtr.Zero,op=IntPtr.Zero,dup=IntPtr.Zero,fr=IntPtr.Zero;int h=-1;int frames=0;bool needRel=false;
 try{var g=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");h=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out dev,out feat,out ctx);Console.Out.WriteLine("D3D11CreateDevice="+h);if(h<0)return 1;h=CreateDXGIFactory1(ref g,out factory);Console.Out.WriteLine("CreateDXGIFactory1="+h);if(h<0)return 1;
 h=Get<Enum>(factory,12)(factory,0,out ad);Console.Out.WriteLine("EnumAdapter0="+h);if(h<0)return 1;h=Get<Enum>(ad,7)(ad,0,out op);Console.Out.WriteLine("EnumOutput0="+h);if(h<0)return 1;h=Get<Dup>(op,22)(op,dev,out dup);Console.Out.WriteLine("DuplicateOutput0="+h+" ptr="+dup.ToInt64());if(h<0)return 1;
 Console.Out.WriteLine("VTABLES_TAIL="+Marshal.ReadIntPtr(Marshal.ReadIntPtr(dup),IntPtr.Size*21).ToString("X"));Console.Out.Flush();var acquire=Get<Acq>(op,0); // Initialize delegate BEFORE modifying IUnknown refcounts for temporary inspection only.
 // Retrieve managed RCW finalizer avoidance (holding an extra AddRef would not make a generic COM IUnknown marshaler know this interface). Query raw IUnknown + a known interface pointer is insufficient; use GCHandle on delegates + keep object ref.
 var rel=Get<Rel>(dup,14);for(int i=0;i<count;i++){h=acquire(dup,5,out fr);Console.Out.WriteLine("Acquire="+h+" frame_i="+i);if(h<0){Console.Out.WriteLine("AcquireStatusCode="+h.ToString("X8"));return 2;}needRel=true;h=rel(dup);Console.Out.WriteLine("Release="+h);if(h<0)return 3;needRel=false;fr=IntPtr.Zero;frames++;Console.Out.Flush();}return frames==count?0:4;
 }catch(Exception e){Console.Out.WriteLine(e.GetType().Name+": "+e.Message);return 98;}finally{if(needRel&&dup!=IntPtr.Zero){try{Get<Rel>(dup,14)(dup);}catch{}}R(fr);R(dup);R(op);R(ad);R(factory);R(ctx);R(dev);}
 }
}
