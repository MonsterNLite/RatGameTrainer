// SPDX-License-Identifier: GPL-3.0-only
// Offline doubles for testing Explore.cs without Unity, Steam or a network connection.
using System;
using System.Collections.Generic;
using RatTrainer;
using UnityEngine;
using Unity.Netcode;
namespace Unity.Netcode.Components {
 public class NetworkTransform {public bool CanCommitToTransform=true;}
}
namespace Unity.Collections {public enum Allocator {Temp}}
namespace Unity.Netcode {
 public class NetworkObject {
    public bool IsSpawned;
    public static int spawned;
    public void Spawn(bool destroyWithScene){IsSpawned=true;spawned++;}
 }
 public enum NetworkDelivery {ReliableSequenced}
 public class FastBufferReader {
    public int Position=8,Length=16;
    readonly byte[] buffer;
    public FastBufferReader(byte[] data){buffer=data;}
    public void ReadBytesSafe(ref byte[] b,int n,int offset){Array.Copy(buffer,0,b,offset,n);}
 }
 public class FastBufferWriter:IDisposable {
    public byte[] buffer=new byte[8];
    int cursor;
    public FastBufferWriter(int length,Unity.Collections.Allocator alloc){}
    public void WriteBytesSafe(byte[] b,int n,int offset){Array.Copy(b,offset,buffer,cursor,n);cursor+=n;}
    public void Dispose(){}
 }
 public class CustomMessagingManager {
    public Action<ulong,FastBufferReader> registered;
    public byte[] sent;
    public ulong target;
    public void RegisterNamedMessageHandler(string c,Action<ulong,FastBufferReader> cb){registered=cb;}
    public void UnregisterNamedMessageHandler(string c){registered=null;}
    public void SendNamedMessage(string c,ulong to,FastBufferWriter writer,NetworkDelivery d){sent=writer.buffer;target=to;}
    public void Deliver(ulong from,int seq,int value){
        byte[] packet=new byte[8];BitConverter.GetBytes(seq).CopyTo(packet,0);BitConverter.GetBytes(value).CopyTo(packet,4);
        registered(from,new FastBufferReader(packet));
    }
 }
 public class NetworkManager {
    public static NetworkManager Singleton=new NetworkManager();
    public bool IsListening=true;
    public const ulong ServerClientId=0;
    public CustomMessagingManager CustomMessagingManager=new CustomMessagingManager();
    public Dictionary<ulong,int> ConnectedClients=new Dictionary<ulong,int>{{2,1}};
    public List<int> ConnectedClientsIds = new List<int>{1};
 }
}
namespace UnityEngine {
 public enum FindObjectsSortMode {None}
 public enum FontStyle {Bold}
 public enum EventType {Repaint}
 public enum TextAnchor {MiddleCenter}
 public class Event {public static Event current=new Event();public EventType type;}
 public static class Screen {public static int height=1080,width=1920;}
 public class Font {
   public static Font CreateDynamicFontFromOSFont(string[] names,int px){return new Font();}
 }
 public class GUIStyle {
   public Font font;
   public GUIStyle(GUIStyle a){}
   public GUIStyle normal {get{return this;}}
   public Color textColor; public FontStyle fontStyle;public TextAnchor alignment;
   public GUIStyle label {get{return this;}} public int fontSize;
 }
 public class Texture2D { public Texture2D(int w,int h){} public void SetPixels(Color[] p){} public void Apply(bool a,bool b){} public static Texture2D whiteTexture;}
 public class GUI {
   public static GUIStyle skin=new GUIStyle(null);
   public static int depth;
   public static Color color;
   public static List<string> labels=new List<string>();
   public static void Label(Rect r,string s,GUIStyle st){labels.Add(s);}
   public static int dots;
   static Rect last;
   public static void DrawTexture(Rect r, Texture2D t){
       // Scene pins have a 6px outline. Don't count the 4px cutout in the chef's radar icon.
       if(last.width==6 && last.height==6 && r.width==4 && r.height==4)dots++;
       last=r;
   }
 }
 public struct Rect {
   public float x,y,width,height;
   public Rect(float a,float b,float c,float d){x=a;y=b;width=c;height=d;}
   public bool Overlaps(Rect r){return x<r.x+r.width && x+width>r.x && y<r.y+r.height && y+height>r.y;}
 }
 public class Color {
   public static Color white;
   public Color(float a,float b,float c,float d=1){}
 }
 public static class Time {public static float unscaledTime;public static int frameCount;}
 public class Camera {public static bool failOne;public Transform transform=new Transform();public Vector3 WorldToScreenPoint(Vector3 a){if(failOne){failOne=false;throw new Exception();}return new Vector3{x=100+a.x*100,y=350,z=1};}}
 public class Mathf {
    public static int Clamp(int x,int a,int b){return Math.Min(b,Math.Max(x,a));}
    public static float Clamp(float x,float a,float b){return Math.Min(b,Math.Max(x,a));}
 }
 public struct Vector3 {
    public float x,y,z;
    public Vector3(float a,float b,float c){x=a;y=b;z=c;}
    public static Vector3 up=new Vector3(0,1,0),down=new Vector3(0,-1,0);
    public Vector3 normalized{get{return this;}}
    public static Vector3 ProjectOnPlane(Vector3 p,Vector3 n){return p;}
    public static Vector3 operator +(Vector3 a, Vector3 b){return new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);}
    public static Vector3 operator *(Vector3 a,float b){return new Vector3(a.x*b,a.y*b,a.z*b);}
    public static float Dot(Vector3 a,Vector3 b){return a.x*b.x;}
    public float sqrMagnitude{get{return x*x;}}
    public static Vector3 operator -(Vector3 a,Vector3 b){return new Vector3{x=a.x-b.x};}
    public static float Distance(Vector3 a,Vector3 b){return Math.Abs(a.x-b.x);}
 }
 public class Transform {public int rotation;public Vector3 position,forward=new Vector3{x=1};}
 public struct RaycastHit {public Vector3 normal,point;public MonoBehaviour collider;}
 public enum QueryTriggerInteraction {Ignore}
 public static class Physics {
    public static bool blocked, noFloor;
    public const int DefaultRaycastLayers=1;
    public static bool Linecast(Vector3 a, Vector3 b,int mask,QueryTriggerInteraction q){return blocked;}
    public static bool CheckSphere(Vector3 a,float r,int mask,QueryTriggerInteraction q){return blocked;}
    public static bool CheckCapsule(Vector3 a,Vector3 b,float r,int mask,QueryTriggerInteraction q){return blocked;}
    public static bool Raycast(Vector3 a,Vector3 b,out RaycastHit h,float range,int mask,QueryTriggerInteraction q){
        h=new RaycastHit{normal=Vector3.up,point=b.y<0?a:new Vector3(6,0,0),collider=new MonoBehaviour()};
        return !noFloor;
    }
    public static MonoBehaviour hit;
    public static bool Linecast(Vector3 a,Vector3 b,out RaycastHit h){h=new RaycastHit{collider=hit};return hit!=null;}
 }
 public class GameObject {
    public static object last;
    public GameObject(string a){}
    public T AddComponent<T>() where T:new(){var v=new T();last=v;return v;}
 }
 public class MonoBehaviour {
   public bool isActiveAndEnabled=true, IsSpawned=true,IsOwner=true;
   public Transform transform=new Transform();
   public static List<object> all=new List<object>();
   public string name;
   public GameObject gameObject;
   public static PickUpInteractable Instantiate(PickUpInteractable p){return new PickUpInteractable();}
   public NetworkObject net=new NetworkObject();
   public RatEatable meal;
   public static void Destroy(GameObject go){GameObject.last=null;}
   public static T[] FindObjectsByType<T>(FindObjectsSortMode mode){return System.Linq.Enumerable.ToArray(System.Linq.Enumerable.OfType<T>(all));}
   public static T FindAnyObjectByType<T>(){return System.Linq.Enumerable.FirstOrDefault(System.Linq.Enumerable.OfType<T>(all));}
   public object parent;
   public T GetComponentInParent<T>() where T:class{return this as T ?? parent as T;}
   public T[] GetComponentsInChildren<T>(){return System.Linq.Enumerable.ToArray(System.Linq.Enumerable.OfType<T>(all.FindAll(i=>((MonoBehaviour)i).parent==this)));}
   public T GetComponent<T>(){
    if (typeof(T)==typeof(NetworkObject))return (T)(object)net;
    if (typeof(T)==typeof(RatEatable))return (T)(object)meal;
    return default(T);
   }
 }
}
public class Var<T>{public T Value;}
public class GameCamera {public static GameCamera instance=new GameCamera();public Camera Cam=new Camera();}
public enum GameState {InGame, Lobby}
public enum LobbyVisibility {FriendsOnly,Private}
public class GameManager {
 public static GameManager instance=new GameManager();
 public Transform GetRatSpawnPoint(){return new Transform();}
 public Transform GetChefSpawnPoint(){return new Transform();}
 public bool IsServer=true;
 public Var<GameState> CurrentGameState=new Var<GameState>();
 public Var<LobbyVisibility> LobbyVisibilityVar=new Var<LobbyVisibility>();
 public List<PlayerController> AllPlayerControllers=new List<PlayerController>();
 public PlayerController GetControlledPlayerControllerForClient(ulong c){return c==2?AllPlayerControllers[0]:null;}
 public PlayerController GetControlledPlayerController(){return AllPlayerControllers[0];}
 public MonoBehaviour RatCage;
 public List<GameGoal> goals=new List<GameGoal>();
 public List<GameGoal> GetCurrentGoals(){return goals;}
}
public enum GameGoal {ClogToiletMale,ChewCables,OpenSafe,HackComputer,PrankCall=14,ExtinguishCandles=16}
public class Computer:MonoBehaviour {
 public Var<bool> IsCompletedVar=new Var<bool>(); public Var<string> PuzzleTextVar=new Var<string>();
}
public enum CableColor {Red,Blue,Green,Purple}
public class Puzzle {public List<CableColor> Sequence=new List<CableColor>{CableColor.Blue,CableColor.Red,CableColor.Purple};}
public class ElectricalBox:MonoBehaviour {
 public List<Puzzle> Puzzles=new List<Puzzle>{new Puzzle()};
 public Puzzle CurrentPuzzle{get{return Puzzles[PuzzleIndexVar.Value];}}
 public Var<int> PuzzleIndexVar=new Var<int>(), CurrentCableIndexVar=new Var<int>();
}
public class PhoneInteractable:MonoBehaviour {public Var<bool> IsCompletedVar=new Var<bool>(); public string WantedNumber="012340";}
public class ExtinguishCandlesGoal:MonoBehaviour {public Var<int> CandlesExtinguishedVar=new Var<int>();public int RequiredAmount=7;}
public class GameDifficultySettings {public static GameDifficultySettings Current=new GameDifficultySettings();}
public class Mousetrap:MonoBehaviour {public Var<bool> HasTriggeredVar=new Var<bool>();public PickUpInteractable Pickup;}
public class ShockTrap:MonoBehaviour {public Var<bool> HasChargeVar=new Var<bool>{Value=true};}

public class SafeInteractable:MonoBehaviour {
 public Var<bool> WasCrackedVar=new Var<bool>();
 public Var<string> WantedCodeVar=new Var<string>();
}
public class SudokuNumberInteractable:MonoBehaviour {
 public int GridX=2,GridY,clicks;public bool sync=true;
 public bool CanBeInteractedBy(RatController r){return true;}
 public void StartInteract(RatController r) {
    clicks++;
    var board=(SudokuObject)parent;
    if(sync) board[GridX,GridY]=(board[GridX,GridY]+1)%10;
 }
}
public class HighlightIfActive:MonoBehaviour {public static List<HighlightIfActive> All=new List<HighlightIfActive>();public GameGoal Goal;}
public class Body {
 public bool enabled=true;
 public Body bounds{get{return this;}}
 public Transform transform=new Transform();
 public Vector3 center{get{return transform.position;}}
 public Vector3 extents=new Vector3(.1f,.2f,.1f);
 public Unity.Netcode.Components.NetworkTransform sync=new Unity.Netcode.Components.NetworkTransform();
 public T GetComponent<T>(){return (T)(object)sync;}
}
public class Poisonable:MonoBehaviour {
 public Var<bool> IsTimingVar=new Var<bool>();public bool started;
 public bool CanBeInteractedBy(PlayerController pc){return true;}
 public void StartInteract(PlayerController pc){started=true;}
}
public class PrefabManager {
 public static PrefabManager instance=new PrefabManager();
 public PickUpInteractable CheeseTrianglePrefab=new PickUpInteractable{ItemId="cheese"},CheeseCubePrefab,Bread,Cookie,TomatoObject,OnionObject,CrumbPrefab,KeyPrefab,PoisonBottlePrefab,ShockTrapPrefab;
}
public class PlayerController:MonoBehaviour {
 public Body CharacterController=new Body();
 public ulong OwnerClientId=2;
 public List<MonoBehaviour> LastInteractedInteractables=new List<MonoBehaviour>(), PossibleInteractables=new List<MonoBehaviour>();
 public bool CanControlCharacter(){return true;}
 public void TeleportTo(Vector3 p,int rotation){CharacterController.transform.position=p;transform.position=p;}
}
public class RatController:PlayerController {
 public enum RatState {Normal,Dead}
 public Var<RatState> RatStateVar=new Var<RatState>();
 public float Health,PoisonTimer;public bool IsPoisoned;
 public Var<float> SprintAmountVar=new Var<float>();
 public float MaxInteractDistance=2;
 public Transform FirstPersonCameraPosition=new Transform();
 public Var<bool> InFirstPersonVar=new Var<bool>{Value=true}; public bool IsHeldByChef;
 public object EnteredObject;
 public bool IsStunnedOrDead(){return false;}
 public PickUpInteractable HeldObject;
}
public class PickUpInteractable:MonoBehaviour {
 public string ItemId;public bool HoldableByRat=true;
 public object HeldBy,InteractingPlayer;
 public bool CanBeInteractedBy(RatController rat){return true;}
 public void StartInteract(RatController rat){rat.HeldObject=this;}
 public void CompleteInstantInteraction(RatController rat){rat.HeldObject=this;}
}
public class RatEnterable {public object EnteredBy;}
public class RatEatable:MonoBehaviour {
 public bool failScan;
 public float FoodAmount {get { if(failScan) throw new InvalidOperationException(); return 1; }}
 public Var<bool> IsTimingVar=new Var<bool>(),IsPoisonedVar=new Var<bool>();
 public PickUpInteractable PickupInteractable=new PickUpInteractable();
 public RatEatable(float x,bool bad=false) {
    transform.position.x=x;PickupInteractable.transform.position.x=x;IsPoisonedVar.Value=bad;
    all.Add(this);
 }
}
public class SudokuObject:MonoBehaviour {
 public Var<int> PuzzleNumberVar=new Var<int>();
 public int GridSize=9;
 public Var<bool> IsCompletedVar=new Var<bool>();
 public Var<SudokuObject> SudokuStateVar=new Var<SudokuObject>();
 public int[] nums=Array.ConvertAll("530070000600195000098000060800060003400803001700020006060000280000419005000080079".ToCharArray(),c=>c-'0');
 private bool[] locked;
 public bool GetLocked(int x,int y){return locked[x+9*y];}
 public int this[int x,int y]{get{return nums[x+y*9];}set{nums[x+y*9]=value;}}
 public SudokuObject(float distance){SudokuStateVar.Value=this;transform.position.x=distance;locked=Array.ConvertAll(nums,n=>n!=0);nums[2]=5;all.Add(this);}
 public bool IsSolved(){return Array.IndexOf(nums,0)<0 && nums[2]==4;}
}
public class Tests {
 static int checks;
 static void Assert(bool ok){checks++; if(!ok){Console.WriteLine("Failed check "+checks);throw new Exception("Failed check "+checks);}}
 static void Call(string name){
   var ob=GameObject.last;
   ob.GetType().GetMethod(name,System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance).Invoke(ob,null);
 }
 public static void Main(){
    var g=GameManager.instance;var r=new RatController();g.AllPlayerControllers.Add(r);
    var c=new ChefController();c.transform.position.x=5;g.AllPlayerControllers.Add(c);
    var n=NetworkManager.Singleton;
    g.IsServer=false;Assert(Explore.Run(1)==-1);
    g.CurrentGameState.Value=GameState.Lobby;
    Assert(Explore.Run(1)==-1 && Explore.Run(2)==-1 && Explore.Run(0)==-1);
    g.CurrentGameState.Value=GameState.InGame;g.IsServer=true;
    n.ConnectedClientsIds.Add(2);Assert(Explore.Run(0)==-1);
    g.LobbyVisibilityVar.Value=LobbyVisibility.Private;
    Assert(Explore.Run(1)==-3);
    var far=new SudokuObject(16);var near=new SudokuObject(1);
    Assert(Explore.Run(1)==51 && near.IsSolved()&&!far.IsSolved());
    var poison=new RatEatable(1,true);
    var held=new RatEatable(2);held.PickupInteractable.HeldBy=c;
    var outside=new RatEatable(17);
    Explore.Pulse((10<<8)|7);Assert(Explore.Run(2)==-9);
    var ok=new RatEatable(8);Assert(Explore.Run(2)==0 && r.HeldObject==ok.PickupInteractable);
    Assert(Explore.Run(2)==-7);
    Assert(Explore.Run(0)==0);
    g.RatCage=new MonoBehaviour();g.RatCage.transform.position.x=7;
    Call("Update");Call("OnGUI");
    Console.WriteLine(string.Join(", ",GUI.labels));
    Assert(GUI.labels.Count==4);
    Explore.Pulse(0);Call("Update");Assert(GameObject.last==null);
    near.nums[2]=5;near.IsOwner=false;far.IsOwner=false;
    g.IsServer=false;
    r.HeldObject=null;
    Explore.Pulse((10<<8)|7);
    Assert(Explore.Run(1)==200 && near.nums[2]==5 && Explore.Run(10)==534678912);
    r.IsHeldByChef=true; Assert(Explore.Run(2)==-8); r.IsHeldByChef=false;
    r.EnteredObject=new object(); Assert(Explore.Run(2)==-8); r.EnteredObject=null;
    Assert(Explore.Run(2)==203 && r.MaxInteractDistance==10);
    Time.frameCount+=2;Call("Update");
    Assert(Explore.Pulse(-2)==-14 && r.HeldObject==null && r.MaxInteractDistance==2);
    r.PossibleInteractables.Add(ok.PickupInteractable);
    Assert(Explore.Run(2)==203 && r.MaxInteractDistance==10);
    Time.frameCount+=2;Call("Update");
    Assert(Explore.Pulse(-2)==205 && r.HeldObject==ok.PickupInteractable && r.MaxInteractDistance==2);
    Time.unscaledTime+=1;Explore.Pulse((10<<8)|7);
    r.HeldObject=null;
    var bus=n.CustomMessagingManager;
    Assert(Explore.Run(0)==0 && bus.registered==null);
    GUI.labels.Clear();Call("Update");Call("OnGUI");Assert(GUI.labels.Count==4);
    var safe=new SafeInteractable();safe.WantedCodeVar.Value="0163";MonoBehaviour.all.Add(safe);
    g.goals.Add(GameGoal.OpenSafe);g.goals.Add(GameGoal.ChewCables);
    Time.unscaledTime+=2;Call("Update");GUI.labels.Clear();Call("OnGUI");
    Assert(GUI.labels.Contains("保险箱   0163"));
    Assert(Explore.Pulse(-3)==(3|(2<<5)|(164<<10)));
    safe.WasCrackedVar.Value=true;Time.unscaledTime+=1;Call("Update");
    Assert(Explore.Pulse(-3)==(3|(2<<5)));
    g.goals.Clear();Time.unscaledTime+=1;Call("Update");Assert(Explore.Pulse(-3)==0);
    var tile=new SudokuNumberInteractable{parent=near};MonoBehaviour.all.Add(tile);r.PossibleInteractables.Add(tile);
    Assert(Explore.Run(1)==203);Call("Update");Assert(tile.clicks==1);
    Assert(Explore.Run(1)==206 && Explore.Pulse(-2)==-16);
    near.nums[2]=5;tile.sync=false;
    Assert(Explore.Run(1)==203);Call("Update");Time.unscaledTime+=3;Call("Update");
    Assert(Explore.Pulse(-2)==-17 && tile.clicks==2);
    tile.sync=true;Assert(Explore.Run(1)==203);r.PossibleInteractables.Clear();Call("Update");
    Assert(Explore.Pulse(-2)==-18 && tile.clicks==2);
    r.PossibleInteractables.Add(tile);Assert(Explore.Run(1)==203);
    for(int step=0;step<10;step++){Time.unscaledTime+=.2f; Call("Update");}
    Assert(near.nums[2]==4 && tile.clicks==11 && Explore.Pulse(-2)==382);
    near.IsCompletedVar.Value=true;Call("Update");Assert(Explore.Pulse(-2)==204);
    near.IsCompletedVar.Value=false;near.nums[2]=5;
    Assert(Explore.Run(2)==203 && r.MaxInteractDistance==10);
    g.LobbyVisibilityVar.Value=LobbyVisibility.FriendsOnly;
    Call("Update");Assert(GameObject.last==null && r.MaxInteractDistance==2);
    g.LobbyVisibilityVar.Value=LobbyVisibility.Private;
    Assert(Explore.Run(0)==0);
    Explore.Pulse((10<<8)|8);Call("Update");
    Assert(bus.registered!=null && Explore.Run(1)==202 && bus.target==0);
    int id=BitConverter.ToInt32(bus.sent,0);
    Assert(BitConverter.ToInt32(bus.sent,4)==1);
    bus.Deliver(9,id,42);Assert(Explore.Pulse(-1)==202);
    bus.Deliver(0,id+1,42);Assert(Explore.Pulse(-1)==202);
    bus.Deliver(0,id,42);Assert(Explore.Pulse(-1)==42);
    Explore.Pulse(0);Call("Update");Assert(bus.registered==null);
    g.IsServer=true;
    near.IsOwner=true;far.IsOwner=true;
    Explore.Pulse((10<<8)|8);Assert(Explore.Run(0)==0);
    bus.Deliver(8,3,1);Assert(near.nums[2]==5);
    bus.Deliver(2,4,1);
    Assert(near.IsSolved() && bus.target==2 && BitConverter.ToInt32(bus.sent,0)==4 && BitConverter.ToInt32(bus.sent,4)==1);
    bus.Deliver(2,5,2);Assert(r.HeldObject==null);
    Time.unscaledTime+=2f;bus.Deliver(2,6,2);
    Assert(r.HeldObject==ok.PickupInteractable && BitConverter.ToInt32(bus.sent,4)==0);
    r.HeldObject=null;
    Explore.Pulse(0);Time.unscaledTime+=2f;bus.Deliver(2,7,2);Assert(r.HeldObject==null);
    Call("Update");Assert(bus.registered==null);
    // Fill a whole board with only simulated clicks and an explicit completion ack.
    g.IsServer=false; r.PossibleInteractables.Clear(); MonoBehaviour.all.Clear();
    var fresh=new SudokuObject(1){IsOwner=false};
    int open=0;
    for(int i=0;i<81;i++) {
        if (fresh.GetLocked(i%9,i/9)) continue;
        var t=new SudokuNumberInteractable{parent=fresh,GridX=i%9,GridY=i/9};
        MonoBehaviour.all.Add(t);r.PossibleInteractables.Add(t);open++;
    }
    Assert(open==51);
    Explore.Pulse(30<<8);Assert(Explore.Run(1)==203);
    int ticks=0;
    while(Explore.Pulse(-2)>=300 && Explore.Pulse(-2)!=382 && ticks++<500) {
        Time.unscaledTime+=.15f; Call("Update");
    }
    Assert(Explore.Pulse(-2)==382 && fresh.IsSolved());
    fresh.IsCompletedVar.Value=true;Call("Update");Assert(Explore.Pulse(-2)==204);
    Console.WriteLine("51 cells, "+ticks+" simulated updates, completion ack received");
    Explore.Pulse(0);Call("Update");
    Assert(GameObject.last==null);
    // Crowded scenes should prefer task pins, then the nearest food.
    MonoBehaviour.all.Clear();
    for (int i=10;i>=1;i--)new RatEatable(3+i*.01f);
    var marker=new HighlightIfActive{Goal=GameGoal.ChewCables};
    marker.transform.position.x=3;
    HighlightIfActive.All.Add(marker);
    g.goals.Add(GameGoal.ChewCables);
    Explore.Pulse((10<<8)|6);Assert(Explore.Run(0)==0);
    GUI.labels.Clear();Call("Update");Call("OnGUI");
    Assert(GUI.labels[0].StartsWith("电缆") && GUI.labels.Count>=4);
    Assert(GUI.labels[2].StartsWith("食物") && GUI.labels[2].Contains("3.0米"));
    Explore.Pulse(0);Call("Update");
    // Private client: teleport only the locally owned and controllable actor.
    MonoBehaviour.all.Clear(); HighlightIfActive.All.Clear();
    Explore.Pulse(10<<8);
    Assert(Explore.Run(31)==-29 && Explore.Run(32)==-29);
    Assert(Explore.Run(30)==0 && Explore.Pulse(-4)==1);
    Assert(Explore.Run(33)==0 && r.transform.position.x==6 && Explore.Pulse(-4)==3);
    Assert(Explore.Run(31)==0 && r.transform.position.x==0);
    Assert(Explore.Run(32)==0 && r.transform.position.x==6);
    r.CharacterController.sync.CanCommitToTransform=false;
    Assert(Explore.Run(35)==-28 && r.transform.position.x==6);
    r.CharacterController.sync.CanCommitToTransform=true;
    Physics.blocked=true;Assert(Explore.Run(35)==-32);Physics.blocked=false;
    Physics.noFloor=true;Assert(Explore.Run(33)==-30 && Explore.Run(35)==-32);Physics.noFloor=false;
    Assert(Explore.Run(35)==0 && r.transform.position.x==7);
    Assert(Explore.Run(37)==-31);
    Assert(Explore.Run(39)==0 && r.transform.position.x==0);
    r.IsPoisoned=true;r.PoisonTimer=.7f;
    Assert(Explore.Run(38)==0 && !r.IsPoisoned && r.PoisonTimer==0);
    Assert(Explore.Run(38)==-20 && Explore.Run(44)==0 && r.Health==1 && r.SprintAmountVar.Value==1);
    r.IsOwner=false;Assert(Explore.Run(30)==-19);r.IsOwner=true;
    var first=new RatEatable(2);var second=new RatEatable(4);var third=new RatEatable(25);
    var busy=new RatEatable(1);busy.PickupInteractable.HeldBy=r;
    Assert(Explore.Run(34)==0 && r.transform.position.x==2);
    Assert(Explore.Run(40)==-23 && Explore.Run(41)==-23 && Explore.Run(42)==-21);
    Assert(Explore.Run(60)==-23 && NetworkObject.spawned==0);
    var cheese=new PickUpInteractable{ItemId="cheese"};
    cheese.transform.position.x=9;MonoBehaviour.all.Add(cheese);
    Assert(Explore.Run(70)==0 && r.transform.position.x==9);
    cheese.HeldBy=c;Assert(Explore.Run(70)==-31);
    g.AllPlayerControllers[0]=c;Call("Update");Assert(Explore.Pulse(-4)==0);
    Assert(Explore.Run(40)==-22);
    var portion=new Poisonable{meal=first};c.PossibleInteractables.Add(portion);
    Assert(Explore.Run(40)==207 && portion.started && c.LastInteractedInteractables.Contains(portion));
    g.AllPlayerControllers[0]=r; r.TeleportTo(new Vector3(),0);
    Explore.Pulse((10<<8)|64);Call("Update");
    Assert(Explore.Run(60)==202 && BitConverter.ToInt32(bus.sent,4)==60 && NetworkObject.spawned==0);
    Assert(Explore.Run(42)==-21 && Explore.Run(43)==-21);
    Explore.Pulse(0);Call("Update");
    Assert(Explore.Pulse(-4)==0 && bus.registered==null);
    g.IsServer=true; Explore.Pulse((10<<8)|8); Assert(Explore.Run(0)==0);
    bus.Deliver(2,9,60);Assert(NetworkObject.spawned==0);
    Explore.Pulse((10<<8)|64);Call("Update");
    bus.Deliver(2,10,42);Assert(!first.IsPoisonedVar.Value);
    bus.Deliver(2,11,60);Assert(NetworkObject.spawned==1);
    bus.Deliver(2,12,60);Assert(NetworkObject.spawned==1 && BitConverter.ToInt32(bus.sent,4)==-35);
    Time.unscaledTime+=2;bus.Deliver(2,13,40);
    Assert(first.IsPoisonedVar.Value && !second.IsPoisonedVar.Value && !busy.IsPoisonedVar.Value);
    Assert(Explore.Run(41)==1 && !first.IsPoisonedVar.Value);
    Assert(Explore.Run(42)==2 && !third.IsPoisonedVar.Value && !busy.IsPoisonedVar.Value);
    Assert(Explore.Run(42)==-27 && Explore.Run(43)==2 && !second.IsPoisonedVar.Value);
    Physics.blocked=true;Assert(Explore.Run(60)==-25);Physics.blocked=false;
    Assert(Explore.Run(61)==-24 && Explore.Run(60)==1 && NetworkObject.spawned==2);
    g.LobbyVisibilityVar.Value=LobbyVisibility.FriendsOnly;Call("Update");
    Assert(Explore.Run(60)==-1 && Explore.Run(42)==-1 && Explore.Run(30)==-1);
    g.LobbyVisibilityVar.Value=LobbyVisibility.Private;g.IsServer=false;
    MonoBehaviour.all.Clear();g.goals.Clear();r.TeleportTo(new Vector3(),0);
    var box=new ElectricalBox(); var cpu=new Computer();cpu.PuzzleTextVar.Value="23+47 = ?";
    var phone=new PhoneInteractable();var candle=new ExtinguishCandlesGoal();candle.CandlesExtinguishedVar.Value=4;
    var zap=new ShockTrap();zap.transform.position.x=7;
    var trap=new Mousetrap();trap.transform.position.x=2;
    MonoBehaviour.all.AddRange(new object[]{box,cpu,phone,candle,trap,zap});
    g.goals.Add(GameGoal.ChewCables);g.goals.Add(GameGoal.HackComputer);
    int scope=(10<<8)|128|32768|65536|131072|(8<<18)|4;
    Explore.Pulse(scope);Assert(Explore.Run(0)==0);
    Call("Update");GUI.labels.Clear();Call("OnGUI");
    string snap=Explore.Report();
    Assert(snap.Contains("23 + 47 = 70") && snap.Contains("蓝 → 红 → 紫"));
    Assert(snap.Contains("[3,0,-20]") && snap.Contains("捕鼠夹"));
    Assert(GUI.labels.Exists(x=>x.Contains("电击陷阱")));
    trap.HasTriggeredVar.Value=true;zap.HasChargeVar.Value=false;box.CurrentCableIndexVar.Value=1;
    Time.unscaledTime+=1;Call("Update");GUI.labels.Clear();Call("OnGUI");
    Assert(!Explore.Report().Contains("蓝") && Explore.Report().Contains("红 → 紫"));
    Assert(!GUI.labels.Exists(x=>x.Contains("捕鼠夹")||x.Contains("电击陷阱")));
    g.goals.Clear();g.goals.Add(GameGoal.PrankCall);g.goals.Add(GameGoal.ExtinguishCandles);
    Time.unscaledTime+=1;Call("Update");
    Assert(Explore.Report().Contains("012340") && Explore.Report().Contains("4 / 7"));
    Assert(Explore.SumHint("100+2=?")==null && Explore.SumHint("2 * 2 = ?")==null);
    g.goals.Clear();g.RatCage=null;MonoBehaviour.all.Clear();
    for(int i=0;i<60;i++)new RatEatable(3+i*.01f);
    Explore.Pulse((10<<8)|2);Call("Update");GUI.dots=0;GUI.labels.Clear();Call("OnGUI");
    Assert(GUI.dots==60 && GUI.labels.Count>3);
    Explore.Pulse((20<<8)|2|128);GUI.dots=0;Call("OnGUI");Assert(GUI.dots==60);
    Camera.failOne=true;GUI.dots=0;Call("OnGUI");Assert(GUI.dots==59 && GameObject.last!=null);
    GUI.dots=0;Call("OnGUI");Assert(GUI.dots==60);
    var stale=(RatEatable)MonoBehaviour.all[15];
    stale.failScan=true;Time.unscaledTime+=1;Call("Update");GUI.dots=0;Call("OnGUI");
    Assert(GUI.dots==59 && Explore.Report().Contains("[5,"));
    stale.failScan=false;Time.unscaledTime+=1;Call("Update");GUI.dots=0;Call("OnGUI");
    Assert(GUI.dots==60);
    Explore.Pulse(0);Call("Update");Assert(Explore.Report()=="{}");
    Console.WriteLine(checks+" checks passed");
    Console.WriteLine("Guest preview, normal pickup, marker rendering, opt-in requests and replies, sender checks, cooldown, shutdown passed.");
 }
}
public class ChefController:PlayerController{public RatController HeldRat;}
