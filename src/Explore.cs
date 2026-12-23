// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using UnityEngine;
using Unity.Netcode;
using Unity.Collections;

namespace RatTrainer {
    public sealed class Explore : MonoBehaviour {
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
            if (ReferenceEquals(active, this)) { Finish(-12); active = null; details = 0; if (fault == 0) fault = -12; }
        }
        static bool Allowed(GameManager gm) {
            if (gm == null || gm.CurrentGameState.Value != GameState.InGame) return false;
            var net = NetworkManager.Singleton;
            return net != null && net.IsListening && (gm.LobbyVisibilityVar.Value == LobbyVisibility.Private
                || (gm.IsServer && net.ConnectedClientsIds.Count == 1));
        }

        // Called from the worker. No Unity objects are accessed on this thread.
        public static int Pulse(int flags) {
            if (flags == -1) return reply;
            if (flags == -2) return result;
            if (flags == -3) return (options & Goals)!=0 && Fresh() ? details : 0;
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
                    var go = new GameObject("RatTrainer.LocalMarkers");
                    active = go.AddComponent<Explore>();
                    if (active == null) { Destroy(go); return -10; }
                }
                active.SyncListener(gm);
                return 0;
            }
            if (result >= 300 && active != null) {
                active.Finish(-16);
                return 206;
            }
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
            var next = (options & Team) != 0 && gm.LobbyVisibilityVar.Value == LobbyVisibility.Private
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
            if (messages == null || hosting || (cmd != 1 && cmd != 2)) return -13;
            pending = ++sequence;
            reply = Waiting;
            Send(NetworkManager.ServerClientId, pending, cmd);
            return Waiting;
        }
        void Receive(ulong sender,FastBufferReader reader) {
            var gm = GameManager.instance;
            if (active != this || !Fresh() || (options & Team)==0 || !Allowed(gm) ||
                gm.LobbyVisibilityVar.Value != LobbyVisibility.Private || reader.Length - reader.Position != 8 ||
                hosting != gm.IsServer) return;
            byte[] bytes = new byte[8];
            reader.ReadBytesSafe(ref bytes,8,0);
            int id = BitConverter.ToInt32(bytes,0), cmd = BitConverter.ToInt32(bytes,4);
            if (!hosting) {
                if (sender == NetworkManager.ServerClientId && pending != 0 && id == pending &&
                    cmd >= -16 && cmd <= 81) { pending = 0; reply = cmd; }
                return;
            }
            if (sender == NetworkManager.ServerClientId || (cmd != 1 && cmd != 2) ||
                !NetworkManager.Singleton.ConnectedClients.ContainsKey(sender)) return;
            float previous;
            if (lastUse.TryGetValue(sender, out previous) && Time.unscaledTime - previous < 1f) return;
            lastUse[sender] = Time.unscaledTime;
            var rat = gm.GetControlledPlayerControllerForClient(sender) as RatController;
            int result = -2;
            if (rat != null && rat.IsSpawned && rat.isActiveAndEnabled && rat.OwnerClientId == sender && !rat.IsStunnedOrDead()) {
                try {
                    result = cmd == 1 ? SolveNearest(rat.transform.position,true) : Pull(rat,Range(),false);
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

        static int Range() { return Mathf.Clamp(options >> 8, 5, 100); }
        static bool Fresh() {
            return (options & 31) != 0 && unchecked((uint)(Environment.TickCount - heartbeat)) < 3000;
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
            progress = board != null ? "SUDOKU   /   START" : "FOOD   /   AIM";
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
            progress = code==204 ? "SUDOKU   /   SOLVED" : code==205 ? "FOOD   /   HELD" :
                code==-14 ? "FOOD   /   NO TARGET" : code==-18 ? "SUDOKU   /   MOVE CLOSER" :
                code==-17 ? "SUDOKU   /   SYNC LOST" : code==-11 ? "FOOD   /   NO SYNC" : "STOPPED";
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
                    progress = "FOOD   /   SYNC";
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
                    progress = "SUDOKU   /   " + (cursor+1) + " OF 81";
                }
                tile.StartInteract(actor);
                return;
            }
            if (result != 382) { result = 382; deadline = now+3f; progress = "SUDOKU   /   SYNC"; }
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
            "MENS WC","CABLES","SAFE","PC","SINK","RING","TRAPS","BOTTLE","WC SINK",
            "WOMENS WC","SIGN","BEER","BELL","TAPE","PHONE","PILL","CANDLES","ALARM","GAS"
        };
        static string GoalName(GameGoal goal) {
            return (uint)goal < Names.Length ? Names[(int)goal] : "TASK";
        }
        struct Pin {
            public Transform target;
            public string caption;
            public Color tint;
            public float distance;
        }
        readonly List<Pin> pins = new List<Pin>(96);
        readonly List<Rect> occupied = new List<Rect>(40);
        RatEatable[] foods;
        SafeInteractable safe;
        float nextScan, nextRefresh;
        int lastOptions;
        string safeText;
        GUIStyle style;
        Camera cameraView;
        Vector3 origin;
        static readonly Color teal = new Color(.44f,1f,.86f);
        static readonly Color amber = new Color(1f,.82f,.37f);
        static readonly Color blue = new Color(.48f,.82f,1f);
        static readonly Color red = new Color(1f,.44f,.48f);
        static readonly Color lilac = new Color(.82f,.66f,1f);
        static readonly Color ink = new Color(.035f,.065f,.12f,.88f);
        static readonly Color shadow = new Color(0,0,0,.36f);

        void Add(Transform target,string caption,Color tint) {
            float d = Vector3.Distance(origin,target.position);
            if (d <= Range()) pins.Add(new Pin {target=target,distance=d,tint=tint,
                caption=caption+"   "+d.ToString("0.0")+"m"});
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
                        safeText = "BAR SAFE    /    "+code;
                    }
                }
            } else safe = null;
            details = packed;
            foreach (var target in HighlightIfActive.All) {
                if (target == null || !target.isActiveAndEnabled || !goals.Contains(target.Goal)) continue;
                if (target.Goal == GameGoal.OpenSafe && safe != null) continue;
                Add(target.transform,GoalName(target.Goal),lilac);
            }
            if (safe != null && !safe.WasCrackedVar.Value) Add(safe.transform,"SAFE",lilac);
            if (gm.RatCage != null && gm.RatCage.isActiveAndEnabled) Add(gm.RatCage.transform,"CAGE",blue);
        }
        static int CompareDistance(Pin a,Pin b) { return a.distance.CompareTo(b.distance); }
        static readonly IComparer<Pin> byDistance = Comparer<Pin>.Create(CompareDistance);
        void Refresh(GameManager gm) {
            float now = Time.unscaledTime;
            bool changed = lastOptions != options;
            if (!changed && now < nextRefresh) return;
            lastOptions = options;
            nextRefresh = now + .20f;
            bool scan = changed || now >= nextScan;
            if (scan) nextScan = now+1f;
            pins.Clear();
            safeText = null;
            var local = gm.GetControlledPlayerController();
            if (local == null) { details = 0; return; }
            origin = local.transform.position;
            if ((options & Goals)!=0) GoalsSnapshot(gm,scan);
            else { details = 0; safe = null; }
            pins.Sort(byDistance);
            int firstFood = pins.Count;
            if ((options & Food)!=0) {
                if (scan) foods = FindObjectsByType<RatEatable>(FindObjectsSortMode.None);
                if (foods != null) foreach (var item in foods) {
                    if (!Free(item)) continue;
                    bool poison = item.IsPoisonedVar.Value;
                    Add(item.transform,poison ? "TOXIC" : "FOOD",poison ? red : amber);
                }
                pins.Sort(firstFood,pins.Count-firstFood,byDistance);
            } else foods = null;
        }
        void Update() {
            var gm = GameManager.instance;
            if (active != this || !Fresh() || !Allowed(gm)) {
                Unlisten();
                if (active == this) { Finish(-12); active = null; details = 0; fault = -12; }
                Destroy(gameObject);
                return;
            }
            try {
                SyncListener(gm);
                Step(gm);
                Refresh(gm);
            } catch (Exception) {
                Finish(-10); fault = -10; details = 0;
                Destroy(gameObject);
            }
        }

        void Badge(Rect rect,float w,float h,string text,Color tint) {
            occupied.Add(rect);
            GUI.color = shadow;
            GUI.DrawTexture(new Rect(rect.x+1,rect.y+2,w,h),Texture2D.whiteTexture);
            GUI.color = ink;
            GUI.DrawTexture(rect,Texture2D.whiteTexture);
            GUI.color = tint;
            GUI.DrawTexture(new Rect(rect.x,rect.y+3,3,h-6),Texture2D.whiteTexture);
            GUI.Label(rect,text,style);
        }
        void Mark(Vector3 world,string label,Color color) {
            var pos = cameraView.WorldToScreenPoint(world);
            if (pos.z <= 0 || pos.x < 0 || pos.x > Screen.width || pos.y < 0 || pos.y > Screen.height) return;
            float h = style.fontSize + 9, w = style.fontSize * (.62f*label.Length+1.1f);
            float x = Mathf.Clamp(pos.x-w/2,4,Screen.width-w-4), y = Screen.height-pos.y;
            for (int slot=0;slot<3;slot++) {
                float top = slot==0 ? y-h-5 : slot==1 ? y+5 : y-2*h-9;
                Rect rect = new Rect(x,Mathf.Clamp(top,4,Screen.height-h-4),w,h);
                bool free = true;
                for (int i=0;i<occupied.Count;i++) if (occupied[i].Overlaps(rect)) { free=false; break; }
                if (!free) continue;
                Badge(rect,w,h,label,color);
                GUI.DrawTexture(new Rect(pos.x-2,y-2,4,4),Texture2D.whiteTexture);
                return;
            }
        }
        void OnGUI() {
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
                    style.alignment = TextAnchor.MiddleCenter;
                    style.normal.textColor = Color.white;
                    style.fontStyle = FontStyle.Bold;
                }
                style.fontSize = Mathf.Clamp(Screen.height / 74,13,24);
                occupied.Clear();
                float h = style.fontSize + 11, w = style.fontSize*14f, x = (Screen.width-w)/2;
                if (safeText != null && (options & Goals)!=0)
                    Badge(new Rect(x,14,w,h),w,h,safeText,lilac);
                if (progress != null && (options & Running)!=0)
                    Badge(new Rect(x,Screen.height-h-55,w,h),w,h,progress,teal);
                if ((options & Players) != 0) {
                    foreach (var pc in gm.AllPlayerControllers) {
                        if (pc == null || pc == local || !pc.isActiveAndEnabled || !pc.IsSpawned) continue;
                        var rat = pc as RatController;
                        if (rat != null && rat.RatStateVar.Value == RatController.RatState.Dead) continue;
                        if (rat == null && !(pc is ChefController)) continue;
                        var cc = pc.CharacterController;
                        var point = cc != null && cc.enabled ? cc.bounds.center : pc.transform.position;
                        float d = Vector3.Distance(origin,point);
                        if (d<=Range()) Mark(point,(rat != null ? "RAT   " : "CHEF   ")+d.ToString("0.0")+"m",rat != null ? teal : red);
                    }
                }
                if (lastOptions == options) foreach (var pin in pins) {
                    if (occupied.Count >= 36) break;
                    if (pin.target != null) Mark(pin.target.position,pin.caption,pin.tint);
                }
            } catch (Exception) {
                Finish(-10); fault = -10; details = 0;
                Destroy(gameObject);
            } finally {
                GUI.color = previousColor;
                GUI.depth = depth;
            }
        }
    }
}
