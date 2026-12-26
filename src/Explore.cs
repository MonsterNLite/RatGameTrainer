// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using UnityEngine;
using Unity.Netcode;
using Unity.Collections;

namespace RatTrainer {
    public sealed partial class Explore : MonoBehaviour {
        const int Players = 1, Food = 2, Goals = 4;
        static Explore active;
        static volatile int options;
        static volatile int heartbeat;
        static volatile int fault;
        const int Team = 8, Waiting = 202;
        const string Channel = "RatTrainer.PrivateTeam.2.2";
        static volatile int reply;
        static int[] answer;
        int pending, sequence;
        CustomMessagingManager messages;
        bool hosting;
        readonly Dictionary<ulong, float> lastUse = new Dictionary<ulong,float>();

        void OnDestroy() {
            Unlisten();
            if (ReferenceEquals(active, this)) { Finish(-12); active = null; report="{}"; details = waypoints = 0; if (fault == 0) fault = -12; }
        }
        static bool Allowed(GameManager gm) {
            if (gm == null || gm.CurrentGameState.Value != GameState.InGame) return false;
            var net = NetworkManager.Singleton;
            return net != null && net.IsListening && (gm.LobbyVisibilityVar.Value == LobbyVisibility.Private
                || (gm.IsServer && net.ConnectedClientsIds.Count == 1));
        }

        // Called from the worker. No Unity objects are accessed on this thread.
        public static int Pulse(int flags) {
            if (flags == -4) return Fresh() ? waypoints : 0;
            if (flags == -1) return reply;
            if (flags == -2) return result;
            if (flags == -3) return (options & Goals)!=0 && Fresh() ? details : 0;
            if ((flags & Navigation)==0) waypoints=0;
            heartbeat = Environment.TickCount;
            options = flags;
            return fault;
        }

        // Called on the next game Update. The guarded action is never replayed.
        public static int Run(int command) {
            var gm = GameManager.instance;
            if (!Allowed(gm)) return -1;
            if (command >= 10 && command <= 18 && answer != null) {
                int row = 0;
                for (int x=0; x<9; x++) row = row*10 + answer[(command-10)*9+x];
                return row;
            }
            var local = gm.GetControlledPlayerController();
            if (local == null) return -2;
            if (command == 0) {
                fault = 0;
                if (active == null) {
                    report="{}";
                    var go = new GameObject("RatTrainer.LocalMarkers");
                    active = go.AddComponent<Explore>();
                    if (active == null) { Destroy(go); return -10; }
                }
                active.SyncListener(gm);
                return 0;
            }
            if (result >= 300 && active != null) {
                if (command >= 30) return -34;
                active.Finish(-16);
                return 206;
            }
            if (command >= 30) return Workshop(gm,local,command);
            var rat = local as RatController;
            if (rat == null || rat.IsStunnedOrDead()) return -2;
            if (!gm.IsServer && (options & Team) != 0) {
                if (active == null || !Fresh()) return -13;
                active.SyncListener(gm);
                return active.SendRequest(command);
            }
            if (!gm.IsServer) {
                if (active == null && Run(0)!=0) return -10;
                if (command==2) return active.StartLocal(rat,null);
            }
            if (command == 1) return SolveNearest(rat.transform.position,gm.IsServer);
            if (command == 2) return Pull(rat, Range(), false);
            return -10;
        }

        // Optional, session-scoped co-op. Only a host who opted in registers
        // a handler. Requests never contain object addresses or a target player.
        void Unlisten() {
            if (messages != null) messages.UnregisterNamedMessageHandler(Channel);
            messages = null;
            pending = 0;
            lastUse.Clear();
        }
        void SyncListener(GameManager gm) {
            var net = NetworkManager.Singleton;
            var next = (options & (Team|Supplies)) != 0 && gm.LobbyVisibilityVar.Value == LobbyVisibility.Private
                ? net.CustomMessagingManager : null;
            if (messages == next && (next == null || hosting == gm.IsServer)) return;
            Unlisten();
            hosting = gm.IsServer;
            if (next != null) {
                next.RegisterNamedMessageHandler(Channel, Receive);
                messages = next;
            }
        }
        void Send(ulong target, int id, int value) {
            using (var w = new FastBufferWriter(8,Allocator.Temp)) {
                w.WriteBytesSafe(BitConverter.GetBytes(id),4,0);
                w.WriteBytesSafe(BitConverter.GetBytes(value),4,0);
                messages.SendNamedMessage(Channel,target,w,NetworkDelivery.ReliableSequenced);
            }
        }
        int SendRequest(int cmd) {
            if (messages == null || hosting || !CanRequest(cmd)) return -13;
            pending = ++sequence;
            reply = Waiting;
            Send(NetworkManager.ServerClientId, pending, cmd);
            return Waiting;
        }
        void Receive(ulong sender,FastBufferReader reader) {
            var gm = GameManager.instance;
            if (active != this || !Fresh() || (options & (Team|Supplies))==0 || !Allowed(gm) ||
                gm.LobbyVisibilityVar.Value != LobbyVisibility.Private || reader.Length - reader.Position != 8 ||
                hosting != gm.IsServer) return;
            byte[] bytes = new byte[8];
            reader.ReadBytesSafe(ref bytes,8,0);
            int id = BitConverter.ToInt32(bytes,0), cmd = BitConverter.ToInt32(bytes,4);
            if (!hosting) {
                if (sender == NetworkManager.ServerClientId && pending != 0 && id == pending &&
                    cmd >= -35 && cmd <= 81) { pending = 0; reply = cmd; }
                return;
            }
            if (sender == NetworkManager.ServerClientId || !CanRequest(cmd) ||
                !NetworkManager.Singleton.ConnectedClients.ContainsKey(sender)) return;
            float previous;
            if (lastUse.TryGetValue(sender, out previous) && Time.unscaledTime - previous < 1f) {
                Send(sender,id,-35); return;
            }
            lastUse[sender] = Time.unscaledTime;
            var pc = gm.GetControlledPlayerControllerForClient(sender);
            var rat = pc as RatController;
            int result = -2;
            if (pc != null && pc.IsSpawned && pc.isActiveAndEnabled && pc.OwnerClientId == sender) {
                try {
                    if (SharedTool(cmd)) {
                        result = !Ready(pc) ? -19 : cmd >= 60 ? Spawn(pc,cmd-60) : ChangeFood(pc,cmd);
                    } else if (rat != null && !rat.IsStunnedOrDead()) {
                        result = cmd == 1 ? SolveNearest(rat.transform.position,true) : Pull(rat,Range(),false);
                    }
                } catch (Exception) { result = -10; }
            }
            Send(sender, id, result);
        }

        static int SolveNearest(Vector3 origin, bool apply) {
            SudokuObject board = null;
            float nearest = float.MaxValue;
            foreach (var puzzle in FindObjectsByType<SudokuObject>(FindObjectsSortMode.None)) {
                if (!puzzle.isActiveAndEnabled || !puzzle.IsSpawned || (apply && !puzzle.IsOwner) ||
                    puzzle.GridSize != 9 || puzzle.IsCompletedVar.Value) continue;
                float d = (puzzle.transform.position - origin).sqrMagnitude;
                if (d < nearest) { nearest = d; board = puzzle; }
            }
            if (board == null) return -3;
            var state = board.SudokuStateVar.Value;
            int[] clues = new int[81];
            for (int i = 0; i < 81; i++) {
                int x = i % 9, y = i / 9;
                if (state.GetLocked(x, y)) {
                    clues[i] = state[x, y];
                    if (clues[i] == 0) return -4;
                }
            }
            int[] solution = Sudoku.Solve(clues);
            if (solution == null) return -4;
            if (!apply) {
                answer = solution;
                return active.StartLocal(GameManager.instance.GetControlledPlayerController() as RatController,board);
            }
            int changed = 0;
            for (int i = 0; i < 81; i++) {
                int x = i % 9, y = i / 9;
                if (state.GetLocked(x, y) || state[x,y] == solution[i]) continue;
                state[x,y] = solution[i];
                changed++;
            }
            if (changed == 0) return -5;
            board.SudokuStateVar.Value = state;
            return board.IsSolved() ? changed : -6;
        }

        static bool Free(RatEatable item) {
            if (item == null || !item.isActiveAndEnabled || !item.IsSpawned ||
                item.FoodAmount <= 0 || item.IsTimingVar.Value) return false;
            var pickup = item.PickupInteractable;
            if (pickup == null || !pickup.isActiveAndEnabled || !pickup.IsSpawned ||
                !pickup.HoldableByRat || pickup.HeldBy != null || pickup.InteractingPlayer != null) return false;
            var container = pickup.GetComponent<RatEnterable>();
            return container == null || container.EnteredBy == null;
        }

        static int Pull(RatController rat, float radius, bool localOnly) {
            if (rat.HeldObject != null) return -7;
            if (rat.IsHeldByChef || rat.EnteredObject != null) return -8;
            float nearest = radius;
            PickUpInteractable chosen = null;
            foreach (var food in FindObjectsByType<RatEatable>(FindObjectsSortMode.None)) {
                if (!Free(food) || food.IsPoisonedVar.Value) continue;
                var pickup = food.PickupInteractable;
                if (localOnly && !rat.PossibleInteractables.Contains(pickup)) continue;
                if (!pickup.CanBeInteractedBy(rat)) continue;
                var d = Vector3.Distance(rat.transform.position, pickup.transform.position);
                if (d <= nearest) { nearest = d; chosen = pickup; }
            }
            if (chosen == null) return localOnly ? -14 : -9;
            if (localOnly) {
                active.wanted = chosen;
                chosen.StartInteract(rat);
                return 201;
            }
            chosen.CompleteInstantInteraction(rat);
            return rat.HeldObject == chosen ? 0 : -11;
        }

        static int Range() { return Mathf.Clamp((options >> 8)&127, 5, 100); }
        static bool Fresh() {
            return (options & AllFeatures) != 0 && unchecked((uint)(Environment.TickCount - heartbeat)) < 3000;
        }
        // Only one ordinary interaction can be in flight. Wait for the game's
        // synchronized cell / held object before advancing or reporting success.
        const int Running = 16;
        static volatile int result, details;
        RatController actor;
        SudokuObject puzzle;
        SudokuNumberInteractable[] cells;
        PickUpInteractable wanted;
        int puzzleId, cursor, expected, previous, seekFrame;
        float due, deadline, originalReach, extendedReach;
        string progress;

        int StartLocal(RatController rat, SudokuObject board) {
            if (rat == null || rat.IsHeldByChef || rat.EnteredObject != null || !rat.CanControlCharacter()) return -8;
            if (board != null) {
                bool focused = false;
                foreach (var item in rat.PossibleInteractables) {
                    var tile = item as SudokuNumberInteractable;
                    if (tile != null && tile.GetComponentInParent<SudokuObject>() == board) focused = true;
                }
                if (!focused) return 200;
                cells = new SudokuNumberInteractable[81];
                foreach (var tile in board.GetComponentsInChildren<SudokuNumberInteractable>()) {
                    if ((uint)tile.GridX < 9 && (uint)tile.GridY < 9) cells[tile.GridX+tile.GridY*9] = tile;
                }
                puzzleId = board.PuzzleNumberVar.Value;
                cursor = 0;
                expected = -1;
            } else {
                if (rat.HeldObject != null) return -7;
                seekFrame = Time.frameCount + 2;
                originalReach = rat.MaxInteractDistance;
                extendedReach = Math.Max(originalReach,Range());
                if (rat.InFirstPersonVar.Value) rat.MaxInteractDistance = extendedReach;
            }
            puzzle = board;
            actor = rat;
            due = deadline = Time.unscaledTime;
            options |= Running;
            result = 300;
            progress = board != null ? "数独求解中" : "正在瞄准";
            return 203;
        }
        void RestoreReach() {
            if (seekFrame != 0 && actor != null && actor.MaxInteractDistance == extendedReach)
                actor.MaxInteractDistance = originalReach;
            seekFrame = 0;
        }
        void Finish(int code) {
            RestoreReach();
            actor = null;
            cells = null;
            wanted = null;
            puzzle = null;
            progress = code==204 ? "数独已完成" : code==205 ? "已拿到食物" :
                code==-14 ? "未瞄准食物" : code==-18 ? "请靠近棋盘" :
                code==-17 ? "数字未同步" : code==-11 ? "拾取未确认" : "已停止";
            result = code;
        }
        void Step(GameManager gm) {
            if (result < 300) return;
            if ((options & Running)==0 || (options & Team)!=0 || gm.IsServer || actor == null ||
                gm.GetControlledPlayerController()!=actor || !actor.CanControlCharacter() ||
                actor.IsStunnedOrDead() || actor.IsHeldByChef || actor.EnteredObject != null) { Finish(-16); return; }
            float now = Time.unscaledTime;
            if (cells == null) {
                if (seekFrame != 0) {
                    if (Time.frameCount < seekFrame) return;
                    RestoreReach();
                    int status = Pull(actor,Range(),true);
                    if (status != 201) { Finish(status); return; }
                    deadline = now + 2.5f;
                    progress = "正在拾取";
                }
                if (wanted != null && actor.HeldObject == wanted) Finish(205);
                else if (now >= deadline || wanted == null || actor.HeldObject != null) Finish(-11);
                return;
            }
            if (puzzle == null || !puzzle.IsSpawned || !puzzle.isActiveAndEnabled ||
                puzzle.PuzzleNumberVar.Value != puzzleId) { Finish(-16); return; }
            if (puzzle.IsCompletedVar.Value) { Finish(204); return; }
            if (now < due) return;
            var state = puzzle.SudokuStateVar.Value;
            while (cursor < 81) {
                int x = cursor%9, y = cursor/9, value = state[x,y];
                if (expected >= 0) {
                    if (value == previous && now < deadline) return;
                    if (value != expected) { Finish(-17); return; }
                    expected = -1;
                }
                if (value == answer[cursor]) { cursor++; continue; }
                var tile = cells[cursor];
                if (tile == null || !tile.isActiveAndEnabled || state.GetLocked(x,y) ||
                    !tile.CanBeInteractedBy(actor) || !Reachable(tile)) { Finish(-18); return; }
                previous = value;
                expected = (value+1)%10;
                deadline = now + 2.5f;
                due = now + .125f;
                if (result != 301+cursor) {
                    result = 301+cursor;
                    progress = "数独  " + (cursor+1) + " / 81";
                }
                tile.StartInteract(actor);
                return;
            }
            if (result != 382) { result = 382; deadline = now+3f; progress = "正在校验"; }
            else if (now >= deadline) Finish(-6);
        }
        bool Reachable(SudokuNumberInteractable tile) {
            if (actor.PossibleInteractables.Contains(tile)) return true;
            if (!actor.InFirstPersonVar.Value || actor.FirstPersonCameraPosition == null) return false;
            var eye = actor.FirstPersonCameraPosition;
            var delta = tile.transform.position - eye.position;
            if (delta.sqrMagnitude > actor.MaxInteractDistance*actor.MaxInteractDistance ||
                Vector3.Dot(eye.forward,delta) <= 0) return false;
            RaycastHit hit;
            return Physics.Linecast(eye.position,tile.transform.position,out hit) &&
                hit.collider.GetComponentInParent<SudokuNumberInteractable>() == tile;
        }

        // One snapshot for both the task cards and the HUD. The low two
        // 5-bit fields are goal IDs + 1. The high field is the 4-digit clue + 1.
        static readonly string[] Names = {
            "男厕","电缆","保险箱","电脑","水槽","戒指","捕鼠夹","瓶子","洗手池",
            "女厕","预订牌","啤酒","铃铛","磁带","电话","安眠药","蜡烛","警报","燃气"
        };
        static string GoalName(GameGoal goal) {
            return (uint)goal < Names.Length ? Names[(int)goal] : "任务";
        }
        struct Pin {
            public Transform target;
            public string caption;
            public Color tint;
            public float distance;
            public int layer;
        }
        readonly List<Pin> pins = new List<Pin>(96);
        readonly List<Rect> occupied = new List<Rect>(40);
        RatEatable[] foods;
        SafeInteractable safe;
        float nextScan, nextRefresh;
        int lastOptions;
        string safeText;
        GUIStyle style;
        static Font hudFont;
        Camera cameraView;
        Vector3 origin;
        static readonly Color neutral = new Color(.97f,.97f,.97f);
        static readonly Color muted = new Color(.82f,.82f,.82f);
        static readonly Color warning = new Color(.08f,.08f,.08f);
        static readonly Color ink = new Color(.055f,.055f,.055f,.85f);
        static readonly Color shadow = new Color(0,0,0,.28f);

        void Add(Transform target,string caption,Color tint,int layer=Goals) {
            float d = Vector3.Distance(origin,target.position);
            if (d<=Range() && layer==Goals && (options & Radar)!=0) Track(target.position,GoalDot,caption);
            if (d <= Range()) pins.Add(new Pin {target=target,distance=d,tint=tint,layer=layer,
                caption=caption+"   "+d.ToString("0.0")+"米"});
        }
        void GoalsSnapshot(GameManager gm,bool scan) {
            var goals = gm.GetCurrentGoals();
            int packed = 0;
            for (int i=0;i<goals.Count && i<2;i++) packed |= ((int)goals[i]+1) << (5*i);
            safeText = null;
            if (goals.Contains(GameGoal.OpenSafe)) {
                if (safe == null && scan) safe = FindAnyObjectByType<SafeInteractable>();
                if (safe != null && safe.isActiveAndEnabled && safe.IsSpawned && !safe.WasCrackedVar.Value) {
                    string code = safe.WantedCodeVar.Value.ToString();
                    int digits;
                    if (code.Length == 4 && int.TryParse(code,out digits) && digits >= 0 && digits.ToString("D4")==code) {
                        packed |= (digits+1)<<10;
                        safeText = "保险箱   "+code;
                    }
                }
            } else safe = null;
            details = packed;
            for (int i=0;i<goals.Count && i<2;i++) {
                try { hints[i]=HintFor(goals[i],scan); }
                catch (Exception) { hints[i]=null; }
            }
            foreach (var target in HighlightIfActive.All) try {
                if (target == null || !target.isActiveAndEnabled || !goals.Contains(target.Goal)) continue;
                if (target.Goal == GameGoal.OpenSafe && safe != null) continue;
                Add(target.transform,GoalName(target.Goal),neutral);
            } catch (Exception) { nextScan=0; }
            if (safe != null && !safe.WasCrackedVar.Value) Add(safe.transform,"保险箱",neutral);
            if (gm.RatCage != null && gm.RatCage.isActiveAndEnabled) Add(gm.RatCage.transform,"笼子",neutral);
        }
        static int CompareDistance(Pin a,Pin b) { return a.distance.CompareTo(b.distance); }
        static readonly IComparer<Pin> byDistance = Comparer<Pin>.Create(CompareDistance);
        void Refresh(GameManager gm) {
            float now = Time.unscaledTime;
            bool changed = lastOptions != options;
            if (!changed && now < nextRefresh) return;
            lastOptions = options;
            nextRefresh = now + ((options & (Radar|Alert))!=0 ? .10f : .18f);
            bool scan = changed || now >= nextScan;
            if (scan) nextScan = now+.60f;
            pins.Clear();
            safeText = null;
            var local = gm.GetControlledPlayerController();
            if (local == null) { details = 0; report="{}"; danger=hints[0]=hints[1]=null; dots.Clear(); return; }
            origin = local.transform.position;
            BeginScan(gm,local,scan);
            // Each layer can outlive individual objects while the scene is changing.
            if ((options & Goals)!=0) {
                try { GoalsSnapshot(gm,scan); }
                catch (Exception) { details=0; safe=null; nextScan=0; }
            }
            else { details = 0; safe = null; }
            pins.Sort(byDistance);
            int firstFood = pins.Count;
            if ((options & Food)!=0) {
                if (scan || foods==null) foods = FindObjectsByType<RatEatable>(FindObjectsSortMode.None);
                if (foods != null) foreach (var item in foods) try {
                    if (!Free(item)) continue;
                    bool poison = item.IsPoisonedVar.Value;
                    Add(item.transform,poison ? "有毒" : "食物",poison ? warning : muted,Food);
                } catch (Exception) { nextScan=0; }
                pins.Sort(firstFood,pins.Count-firstFood,byDistance);
                if ((options & Radar)!=0) for (int i=firstFood;i<pins.Count && dots.Count<64;i++) try {
                    var pin=pins[i];
                    if(pin.target!=null) Track(pin.target.position,pin.tint.Equals(warning)?ToxicDot:FoodDot,null);
                } catch (Exception) { nextScan=0; }
            } else foods = null;
            Publish();
        }
        void Update() {
            var gm = GameManager.instance;
            if (active != this || !Fresh() || !Allowed(gm)) {
                Unlisten();
                if (active == this) { Finish(-12); active = null; report="{}"; details = waypoints = 0; fault = -12; }
                Destroy(gameObject);
                return;
            }
            try {
                SyncListener(gm);
                if (waypoints != 0 && (traveler == null || gm.GetControlledPlayerController() != traveler ||
                    (options & Navigation)==0)) waypoints = 0;
                Step(gm);
            } catch (Exception) {
                Finish(-10);
            }
            // A despawning target must not unregister co-op or end a pending action.
            try { Refresh(gm); }
            catch (Exception) { nextScan=0; report="{}"; }
        }

        void Badge(Rect rect,float w,float h,string text,Color tint) {
            occupied.Add(rect);
            GUI.color = shadow;
            GUI.DrawTexture(new Rect(rect.x+1,rect.y+2,w,h),Texture2D.whiteTexture);
            GUI.color = tint.Equals(warning) ? neutral : ink;
            GUI.DrawTexture(rect,Texture2D.whiteTexture);
            GUI.color = tint;
            GUI.DrawTexture(new Rect(rect.x,rect.y+3,3,h-6),Texture2D.whiteTexture);
            GUI.Label(rect,text,style);
        }
        void Mark(Vector3 world,string label,Color color) {
            var pos = cameraView.WorldToScreenPoint(world);
            if (pos.z <= 0 || pos.x < 0 || pos.x > Screen.width || pos.y < 0 || pos.y > Screen.height) return;
            float h=style.fontSize+9, w=style.fontSize*(.64f*label.Length+3.0f);
            float y=Screen.height-pos.y;
            // Keep the point even when a full label will not fit. Label density
            // scales with resolution and never removes an entire layer.
            if (occupied.Count<labelBudget) for (int slot=0;slot<8;slot++) {
                float left=pos.x-w/2;
                float top=(slot%2==0 ? y-h-6 : y+6);
                if (slot==2 || slot==3) top+=slot==2 ? -h-4 : h+4;
                if (slot>=4) left+=slot<6 ? w+5 : -w-5;
                Rect rect=new Rect(Mathf.Clamp(left,4,Screen.width-w-4),Mathf.Clamp(top,4,Screen.height-h-4),w,h);
                bool free=true;
                for (int i=0;i<occupied.Count;i++) if (occupied[i].Overlaps(rect)) { free=false;break; }
                if (!free) continue;
                Badge(rect,w,h,label,color);
                if (slot>=4) {
                    float edge=slot<6 ? rect.x : rect.x+w;
                    Bar(Math.Min(edge,pos.x),y,Math.Abs(edge-pos.x),1,muted);
                }
                break;
            }
            Bar(pos.x-3,y-3,6,6,ink);
            Bar(pos.x-2,y-2,4,4,neutral);
        }
        int labelBudget;
        void OnGUI() {
            if ((options & (Players|Goals|Food|Running|ScoutMask))==0) return;
            if (Event.current.type != EventType.Repaint || active != this || !Fresh()) return;
            var gm = GameManager.instance;
            if (!Allowed(gm) || GameCamera.instance == null) return;
            cameraView = GameCamera.instance.Cam;
            var local = gm.GetControlledPlayerController();
            if (cameraView == null || local == null) return;
            origin = local.transform.position;
            var previousColor = GUI.color;
            int depth = GUI.depth;
            try {
                GUI.depth = -500;
                if (style == null) {
                    style = new GUIStyle(GUI.skin.label);
                    if (hudFont == null) hudFont = Font.CreateDynamicFontFromOSFont(new string[]{"Microsoft YaHei UI","Microsoft YaHei","SimHei"},18);
                    if (hudFont != null) style.font = hudFont;
                    style.alignment = TextAnchor.MiddleCenter;
                    style.normal.textColor = Color.white;
                    style.fontStyle = FontStyle.Bold;
                }
                style.fontSize = Mathf.Clamp(Screen.height / 74,13,24);
                occupied.Clear();
                float h = style.fontSize + 11, w = style.fontSize*14f, x = (Screen.width-w)/2;
                labelBudget=Mathf.Clamp(Screen.width*Screen.height/(style.fontSize*style.fontSize*160),28,96);
                try { DrawScope(h); } catch (Exception) { nextScan=0; }
                if ((options & Goals)!=0) {
                    float top=14;
                    foreach (var hint in hints) if (!String.IsNullOrEmpty(hint)) {
                        float width=Math.Max(w,style.fontSize*(hint.Length*.8f+2));
                        Badge(new Rect((Screen.width-width)/2,top,width,h),width,h,hint,neutral);
                        top+=h+4;
                    }
                }
                if (progress != null && (options & Running)!=0)
                    Badge(new Rect(x,Screen.height-h-55,w,h),w,h,progress,neutral);
                if ((options & Players) != 0) {
                    foreach (var pc in gm.AllPlayerControllers) try {
                        if (pc == null || pc == local || !pc.isActiveAndEnabled || !pc.IsSpawned) continue;
                        var rat = pc as RatController;
                        if (rat != null && rat.RatStateVar.Value == RatController.RatState.Dead) continue;
                        if (rat == null && !(pc is ChefController)) continue;
                        var cc = pc.CharacterController;
                        var point = cc != null && cc.enabled ? cc.bounds.center : pc.transform.position;
                        float d = Vector3.Distance(origin,point);
                        if (d<=Range()) Mark(point,(rat != null ? "老鼠   " : "厨师   ")+d.ToString("0.0")+"米",rat != null ? neutral : warning);
                    } catch (Exception) { nextScan=0; }
                }
                foreach (var pin in pins) {
                    if ((options & pin.layer)==0) continue;
                    try { if (pin.target!=null) Mark(pin.target.position,pin.caption,pin.tint); }
                    catch (Exception) { nextScan=0; }
                }
            } catch (Exception) {
                style=null; nextScan=0;
            } finally {
                GUI.color = previousColor;
                GUI.depth = depth;
            }
        }
    }
}
