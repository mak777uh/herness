# T-622 read-only display/capture inventory for THIS host; no video streams read, no device install, no HDCP changes.
# Enumerates native DXGI adapters/outputs + SetupAPI camera/video capture classes, returns JSON on stdout ONLY.
$ErrorActionPreference='Stop'
$native=@'
using System;using System.Runtime.InteropServices;using System.Text;using System.Collections.Generic;
public static class DisplayInventory622{
 [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr a,uint driver,IntPtr sw,uint flags,IntPtr lev,uint num,uint sdk,out IntPtr d,out IntPtr f,out IntPtr c);
 [DllImport("dxgi.dll",CharSet=CharSet.Unicode)] static extern int CreateDXGIFactory1(ref Guid id,out IntPtr fac);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Next(IntPtr self,uint index,out IntPtr item);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Text(IntPtr self,out IntPtr text);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int NativeDesc(IntPtr self,IntPtr data);
 [UnmanagedFunctionPointer(CallingConvention.StdCall)]delegate int Status(IntPtr self,out int status);
 static IntPtr V(IntPtr o,int i){return Marshal.ReadIntPtr(Marshal.ReadIntPtr(o),i*IntPtr.Size);}
 static void Rel(IntPtr p){if(p!=IntPtr.Zero)Marshal.Release(p);}
 static string Str(IntPtr o,int idx){IntPtr p=IntPtr.Zero;try{int h=((Text)Marshal.GetDelegateForFunctionPointer(V(o,idx),typeof(Text)))(o,out p);if(h<0||p==IntPtr.Zero)return "n/a";try{return Marshal.PtrToStringUni(p);}finally{Marshal.Release(p);}}catch(Exception e){if(p!=IntPtr.Zero)Marshal.Release(p);return e.GetType().Name;} }
 static int[] Ints(IntPtr o,uint index,int count,int off,int bytes){IntPtr p=Marshal.AllocHGlobal(bytes);try{int h=((NativeDesc)Marshal.GetDelegateForFunctionPointer(V(o,(int)index),typeof(NativeDesc)))(o,p);int[] z=new int[count];if(h>=0)for(int i=0;i<count;i++)z[i]=Marshal.ReadInt32(p,off+i*4);return z;}finally{Marshal.FreeHGlobal(p);}}
 public static Dictionary<string,object> Inspect(){var q=new Dictionary<string,object>();IntPtr d=IntPtr.Zero,ctx=IntPtr.Zero,eff=IntPtr.Zero,fa=IntPtr.Zero,ad=IntPtr.Zero,op=IntPtr.Zero;int h=-1;bool hardware=false;
 try{int ver=Environment.OSVersion.Version.Major*65536+Environment.OSVersion.Version.Minor*4096+Environment.OSVersion.Version.Build*4;q["os_version_int"]=ver;
 try{IntPtr qd;h=D3D11CreateDevice(IntPtr.Zero,1,IntPtr.Zero,0,IntPtr.Zero,0,7,out qd,out eff,out ctx);d=qd;q["hardware_d3d11_hr"]="0x"+h.ToString("X8");hardware=h>=0;Rel(eff);eff=IntPtr.Zero;}catch(Exception e){q["hardware_d3d11_hr"]="unavailable";q["hardware_d3d11_exception"]=e.GetType().Name;hardware=false;}
 if(hardware){Guid g=new Guid("770aae78-f26f-4dba-a829-253c83d1b387");h=CreateDXGIFactory1(ref g,out fa);q["factory1_hr"]="0x"+h.ToString("X8");}q["factory1_hr"]=q.ContainsKey("factory1_hr")?q["factory1_hr"]:"not_attempted_no_device";
 int maxAdapters=hardware?16:0;var adapters=new System.Collections.Generic.List<object>();
 for(int a=0;a<maxAdapters;a++){IntPtr cap=ad;h=((Next)Marshal.GetDelegateForFunctionPointer(V(fa,12),typeof(Next)))(fa,(uint)a,out cap);ad=cap;if(h<0){q["adapter_enum_stop_hr"]="0x"+h.ToString("X8");break;}var row=new Dictionary<string,object>();row["adapter_index"]=a;row["adapter_factory_hr"]="0x"+h.ToString("X8");
 IntPtr da=IntPtr.Zero,hack=IntPtr.Zero;var dx=new Guid("0ec870a6-5d7e-4c22-8cfc-5baae07616ed");try{int hrip=Marshal.QueryInterface(ad,ref dx,out da);if(hrip<0){row["adapter_description_query_hr"]="0x"+hrip.ToString("X8");}else{row["adapter_description"]=Str(da,6);}var ai=new Guid("29038f61-3839-4626-91fd-086879011a05");int hi=Marshal.QueryInterface(ad,ref ai,out hack);if(hi>=0){int state=0;int hq=((Status)Marshal.GetDelegateForFunctionPointer(V(hack,8),typeof(Status)))(hack,out state);row["attached_to_desktop"]=hq>=0&&state!=0;if(hq<0)row["attached_hr"]="0x"+hq.ToString("X8");}else row["attached_response"]="QueryInterface failed, not proof detached";int[] luid=Ints(ad,8,2,16,24);if(luid.Length==2){row["luid_low_high"]=luid[0].ToString("X8")+":"+luid[1].ToString("X8");}}
 finally{Rel(da);Rel(hack);}
 var outs=new System.Collections.Generic.List<object>();row["max_output_slots_attempted"]=8;for(int outidx=0;outidx<8;outidx++){IntPtr tar=op;h=((Next)Marshal.GetDelegateForFunctionPointer(V(ad,7),typeof(Next)))(ad,(uint)outidx,out tar);op=tar;if(h<0){row["enumeration_stopped_after_outputs"]=outidx;row["enumeration_stop_hr"]="0x"+h.ToString("X8");break;}int[] rect=Ints(op,7,4,64,96);int[] rate=Ints(op,8,6,24,28);var o=new Dictionary<string,object>();o["output_index"]=outidx;o["output_name"]=Str(op,7);o["desktop_left_top_right_bottom"]=rect;o["mode_count"]=rate.Length==6?rate[0]:null;if(rate.Length==6&&rate[0]>0){o["first_mode_width_height_px"]=new int[]{rate[2],rate[3]};o["first_mode_refresh_num_den"]=new long[]{(uint)rate[4]>>>0,(uint)rate[5]>>>0};}outs.Add(o);Rel(op);op=IntPtr.Zero;}
 row["outputs"]=(System.Collections.Generic.List<object>)outs;adapters.Add(row);Rel(ad);ad=IntPtr.Zero;}q["adapters"]=adapters;q["outputs_count"]=adapters.Count>0&&adapters[0] is Dictionary<string,object>?((System.Collections.Generic.List<object>)((Dictionary<string,object>)adapters[0])["outputs"]).Count:0;return q;
 }catch(Exception e){q["probe_error"]=e.GetType().Name+": "+e.Message;return q;}finally{Rel(fa);Rel(ad);Rel(op);Rel(ctx);Rel(d);}
 }
}
'@
$graphics=@'
using System;using System.Runtime.InteropServices;using System.Collections.Generic;
public static class CaptureInventory622{
 [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]struct ClassInfo{public uint size;public Guid classGuid;public uint flags;public IntPtr name;public IntPtr icon;}
 [DllImport("setupapi.dll",CharSet=CharSet.Unicode,SetLastError=true)]static extern IntPtr SetupDiGetClassDevs(ref Guid g,IntPtr en,IntPtr parent,uint opts);
 [DllImport("setupapi.dll",SetLastError=true)]static extern bool SetupDiEnumDeviceInfo(IntPtr set,uint n,ref SP device);
 [DllImport("setupapi.dll",CharSet=CharSet.Unicode,SetLastError=true)]static extern bool SetupDiGetDeviceRegistryProperty(IntPtr set,ref SP data,uint property,out uint type,byte[] buf,uint length,out uint needed);
 [DllImport("setupapi.dll")]static extern bool SetupDiDestroyDeviceInfoList(IntPtr set);
 [DllImport("user32.dll",SetLastError=true)]static extern uint GetWindowThreadProcessId(IntPtr w,out uint p);
 [StructLayout(LayoutKind.Sequential)]struct SP{public uint sz;public Guid cls;public uint state,config;public IntPtr desc,ids;}
 static string Text(byte[] a,int n){if(n<2)return "";int end=Math.Min(n,a.Length);while(end>=2&&a[end-1]==0&&a[end-2]==0)end-=2;return System.Text.Encoding.Unicode.GetString(a,0,end).TrimEnd(new char[]{'\0'});}
 public static List<object> List(bool cameras){var list=new System.Collections.Generic.List<object>();var g=cameras?new Guid("e5323777-f976-4f5b-9b55-b94699c46e44"):new Guid("4d36e968-e325-11ce-bfc1-08002be10318");IntPtr set=SetupDiGetClassDevs(ref g,IntPtr.Zero,IntPtr.Zero,18);if(set==new IntPtr(-1))return list;try{for(uint i=0;i<512;i++){SP dev=new SP();dev.sz=(uint)Marshal.SizeOf(typeof(SP));if(!SetupDiEnumDeviceInfo(set,i,ref dev))break;var row=new Dictionary<string,object>();row["index"]=i;row["class"]=cameras?"Camera":"Display";row["status_code"]=dev.config;row["install_state_code"]=dev.state;byte[] desc=new byte[1024],ids=new byte[1024];uint type,n;if(SetupDiGetDeviceRegistryProperty(set,ref dev,0,out type,desc,(uint)desc.Length,out n))row["friendly_display_name"]=Text(desc,(int)n);if(SetupDiGetDeviceRegistryProperty(set,ref dev,1,out type,ids,(uint)ids.Length,out n))row["instance_id"]=Text(ids,(int)n);list.Add(row);}}finally{SetupDiDestroyDeviceInfoList(set);}return list;}
}
'@
Add-Type -TypeDefinition $native;Add-Type -TypeDefinition $graphics
$inv=[DisplayInventory622]::Inspect();$caps=[CaptureInventory622]::List($true)
$devs=@();foreach($c in Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue){if($c.PNPClass -eq 'Camera'){$devs+= [ordered]@{class=$c.PNPClass;name=$c.Name;status=$c.Status;present=$c.Present}}}
$gpu=@(Get-PnpDevice -Class Display -PresentOnly -ErrorAction SilentlyContinue|ForEach-Object {[ordered]@{name=$_.FriendlyName;status=$_.Status;device_class=$_.Class}})
$info=[ordered]@{scope='Read-only device/interface inventory; no streaming capture, no device installs, no HDCP changes.';admin=$false;os=[Environment]::OSVersion.Version.ToString();powershell_version=$PSVersionTable.PSVersion.ToString();session_name=$env:SESSIONNAME;graphics_interface=$inv;camera_class_devices=$caps;camera_pnp_entities=$devs;cim_gpu_present=$gpu;capture_conclusion='Check native/SetupAPI records; camera format and pixel stream require separate test; USB capture card absence cannot be inferred from all possible device classes.'}|ConvertTo-Json -Depth 12
[Console]::Out.Write($info)
