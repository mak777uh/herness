// T-622 read-only interface/device metadata. No GDI screenshots, video stream opening, or HDCP/device writes.
using System;using System.Runtime.InteropServices;using System.Collections.Generic;
public static class DisplayInventory622 {
 [DllImport("d3d11.dll")]static extern int D3D11CreateDevice(IntPtr a,uint driver,IntPtr sw,uint flags,IntPtr lev,uint num,uint sdk,out IntPtr d,out IntPtr f,out IntPtr c);
 [DllImport("dxgi.dll",CharSet=CharSet.Unicode)]static extern int CreateDXGIFactory1(ref Guid g,out IntPtr fac);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FnEnum(IntPtr self,uint i,out IntPtr item);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FnText(IntPtr self,out IntPtr text);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int FnAttr(IntPtr self,out int attr);
 static T Del<T>(IntPtr self,int i)where T:class{return (T)(object)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(Marshal.ReadIntPtr(self),i*IntPtr.Size),typeof(T));}
 static void Rel(IntPtr p){if(p!=IntPtr.Zero)Marshal.Release(p);}
 static string Name(IntPtr o,int slot){IntPtr p=IntPtr.Zero;try{int h=((FnText)Del<FnText>(o,slot))(o,out p);if(h>=0&&p!=IntPtr.Zero)try{return Marshal.PtrToStringUni(p);}finally{Marshal.Release(p);}return "unavailable hr="+h.ToString("X8");}catch(Exception e){return "metadata_error "+e.GetType().Name;}}
 static int[] Desc(IntPtr o,uint idx,int off){IntPtr p=Marshal.AllocHGlobal(300);for(int k=0;k<75;k++)Marshal.WriteInt32(p,k*4,0);try{int hr=((ReadDesc)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(Marshal.ReadIntPtr(o),idx*IntPtr.Size),typeof(ReadDesc)))(o,p);return new int[]{hr,Marshal.ReadInt32(p,off),Marshal.ReadInt32(p,off+4),Marshal.ReadInt32(p,off+8),Marshal.ReadInt32(p,off+12)};}finally{Marshal.FreeHGlobal(p);}}
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int ReadDesc(IntPtr self,IntPtr buf);
 public static Dictionary<string,object> Read(){var r=new Dictionary<string,object>();IntPtr d=IntPtr.Zero,c=IntPtr.Zero,e=IntPtr.Zero;int hr=-1;bool device=false;try{
 r["os_version_int"]=Environment.OSVersion.Version.Major*65536+Environment.OSVersion.Version.Minor*4096+Environment.OSVersion.Version.Build*4;
 try{hr=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out d,out e,out c);r["hardware_d3d11_hr"]="0x"+hr.ToString("X8");device=hr>=0;Rel(e);e=IntPtr.Zero;}catch(Exception ex){r["hardware_d3d11_hr"]="unavailable";r["hardware_d3d11_exception"]=ex.GetType().Name;device=false;}
 IntPtr fa=IntPtr.Zero;var adRows=new List<object>();if(device){Guid g=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");hr=CreateDXGIFactory1(ref g,out fa);r["factory1_hr"]="0x"+hr.ToString("X8");if(hr>=0){
 var ea=Del<FnEnum>(fa,12);for(uint a=0;a<8;a++){IntPtr ad=IntPtr.Zero;hr=ea(fa,a,out ad);if(hr<0){r["adapter_enum_stop_hr"]="0x"+hr.ToString("X8");break;}var ar=new Dictionary<string,object>();ar["adapter_index"]=a;ar["adapter_name"]=Name(ad,9);ar["adapter_luid_low_high"]=Desc(ad,8,16);var eo=Del<FnEnum>(ad,7);var outs=new List<object>();for(uint o=0;o<6;o++){IntPtr op=IntPtr.Zero;hr=eo(ad,o,out op);if(hr<0){ar["output_enum_stop_hr"]="0x"+hr.ToString("X8");break;}var or=new Dictionary<string,object>();or["output_index"]=o;or["output_name"]=Name(op,7);or["desktop_bounds_hr_left_top_right_bottom"]=Desc(op,7,64);or["current_mode_hr_first_mode_xy_refresh_num_den"]=Desc(op,8,24);outs.Add(or);Rel(op);}ar["outputs"]=outs;adRows.Add(ar);Rel(ad);}}
 } r["adapters"]=adRows;return r;}catch(Exception ex){r["inventory_error"]=ex.GetType().Name+": "+ex.Message;return r;}finally{Rel(e);Rel(c);Rel(d);}
 }
}
