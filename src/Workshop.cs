// SPDX-License-Identifier: GPL-3.0-only
using System;
using UnityEngine;
using Unity.Netcode;
using Unity.Netcode.Components;

namespace RatTrainer {
    public sealed partial class Explore {
        const int Navigation = 32, Supplies = 64;
        static volatile int waypoints;
        PlayerController traveler;
        Vector3 home, back;

        // Commands 30-39 and 70-79 never leave this client. Only items from
        // the fixed prefab list and single-food actions can be requested.
        static bool SharedTool(int cmd) {
            return cmd == 40 || cmd == 41 || (cmd >= 60 && cmd <= 69);
        }
        static bool CanRequest(int cmd) {
            if (cmd == 1 || cmd == 2) return (options & Team) != 0;
            return SharedTool(cmd) && (options & Supplies) != 0;
        }
        static bool Ready(PlayerController pc) {
            if (pc == null || !pc.IsSpawned || !pc.isActiveAndEnabled) return false;
            var rat = pc as RatController;
            if (rat != null) return !rat.IsStunnedOrDead() && !rat.IsHeldByChef && rat.EnteredObject == null;
            var chef = pc as ChefController;
            return chef != null && chef.HeldRat == null;
        }
        static int Workshop(GameManager gm,PlayerController pc,int cmd) {
            if (!Ready(pc) || !pc.IsOwner || !pc.CanControlCharacter()) return -19;
            if (cmd == 38 || cmd == 44) {
                var rat = pc as RatController;
                if (rat == null) return -2;
                if (cmd == 38 && !rat.IsPoisoned && rat.PoisonTimer <= 0) return -20;
                rat.IsPoisoned = false;
                rat.PoisonTimer = 0;
                if (cmd == 44) {
                    rat.Health = 1;
                    rat.SprintAmountVar.Value = 1;
                }
                return 0;
            }
            if (cmd == 42 || cmd == 43) {
                return gm.IsServer ? ChangeFood(pc,cmd) : -21;
            }
            if (SharedTool(cmd)) {
                if (gm.IsServer) return cmd >= 60 ? Spawn(pc,cmd-60) : ChangeFood(pc,cmd);
                if (CanRequest(cmd)) {
                    if (active == null || !Fresh()) return -13;
                    active.SyncListener(gm);
                    return active.SendRequest(cmd);
                }
                if (cmd == 40 && pc is ChefController) {
                    foreach (var obj in pc.PossibleInteractables) {
                        var target = obj as Poisonable;
                        if (target == null || !target.isActiveAndEnabled || target.IsTimingVar.Value ||
                            !target.CanBeInteractedBy(pc)) continue;
                        var food = target.GetComponent<RatEatable>();
                        if (!Free(food) || food.IsPoisonedVar.Value) continue;
                        target.StartInteract(pc);
                        if (!pc.LastInteractedInteractables.Contains(target)) pc.LastInteractedInteractables.Add(target);
                        return 207;
                    }
                    return -22;
                }
                return -23;
            }
            if (cmd < 30 || (cmd > 39 && cmd < 70) || cmd > 79) return -10;
            if (active == null && Run(0) != 0) return -10;
            options |= Navigation;
            return active.Travel(gm,pc,cmd);
        }

        // Use the game's own registered prefab references, never client supplied paths.
        static PickUpInteractable Template(int slot) {
            var pm = PrefabManager.instance;
            if (pm == null) return null;
            switch (slot) {
                case 0: return pm.CheeseTrianglePrefab;
                case 1: return pm.CheeseCubePrefab;
                case 2: return pm.Bread;
                case 3: return pm.Cookie;
                case 4: return pm.TomatoObject;
                case 5: return pm.OnionObject;
                case 6: return pm.CrumbPrefab;
                case 7: return pm.KeyPrefab;
                case 8: return pm.PoisonBottlePrefab;
                case 9: return pm.ShockTrapPrefab;
                default: return null;
            }
        }
        static int Spawn(PlayerController pc,int slot) {
            if (!GameManager.instance.IsServer) return -21;
            var template = Template(slot);
            if (template == null || template.GetComponent<NetworkObject>() == null) return -24;
            var cc = pc.CharacterController;
            if (cc == null) return -19;
            var center = cc.bounds.center;
            var rat = pc as RatController;
            var heading = rat != null && rat.FirstPersonCameraPosition != null ?
                rat.FirstPersonCameraPosition.forward : cc.transform.forward;
            var forward = Vector3.ProjectOnPlane(heading,Vector3.up).normalized;
            if (forward.sqrMagnitude < .5f) forward = cc.transform.forward;
            float offset = cc.bounds.extents.x + .38f;
            Vector3 point = center + forward*offset + Vector3.up*.10f;
            if (Physics.Linecast(center,point,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore) ||
                Physics.CheckSphere(point,.10f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)) return -25;
            PickUpInteractable clone = null;
            try {
                clone = Instantiate(template);
                clone.transform.position = point;
                var net = clone.GetComponent<NetworkObject>();
                net.Spawn(true);
                if (net.IsSpawned) return 1;
            } catch (Exception) {
                if (clone != null && clone.IsSpawned) return 1;
            }
            if (clone != null) Destroy(clone.gameObject);
            return -26;
        }

        static int ChangeFood(PlayerController pc,int cmd) {
            if (!GameManager.instance.IsServer) return -21;
            bool toxic = cmd == 40 || cmd == 42, batch = cmd >= 42;
            float limit = Range();
            RatEatable selected = null;
            int changed = 0;
            foreach (var item in FindObjectsByType<RatEatable>(FindObjectsSortMode.None)) {
                if (!Free(item) || item.IsPoisonedVar.Value == toxic) continue;
                float distance = Vector3.Distance(pc.transform.position,item.transform.position);
                if (distance > limit) continue;
                if (batch) {
                    item.IsPoisonedVar.Value = toxic;
                    if (item.IsPoisonedVar.Value == toxic) changed++;
                } else { limit = distance; selected = item; }
            }
            if (selected != null) {
                selected.IsPoisonedVar.Value = toxic;
                if (selected.IsPoisonedVar.Value == toxic) changed++;
            }
            return changed > 0 ? changed : -27;
        }

        static Transform NearestPickup(PlayerController pc,int slot) {
            var template = Template(slot);
            if (template == null) return null;
            float limit = float.MaxValue;
            Transform nearest = null;
            foreach (var item in FindObjectsByType<PickUpInteractable>(FindObjectsSortMode.None)) {
                if (!item.IsSpawned || !item.isActiveAndEnabled || item.HeldBy != null || item.InteractingPlayer != null) continue;
                if (string.IsNullOrEmpty(template.ItemId) ? item.name != template.name+"(Clone)" && item.name != template.name :
                    item.ItemId != template.ItemId) continue;
                var container = item.GetComponent<RatEnterable>();
                if (container != null && container.EnteredBy != null) continue;
                var food = item.GetComponent<RatEatable>();
                if (food != null && (food.IsPoisonedVar.Value || food.IsTimingVar.Value || food.FoodAmount <= 0)) continue;
                float d = Vector3.Distance(pc.transform.position,item.transform.position);
                if (d < limit) { limit=d; nearest=item.transform; }
            }
            return nearest;
        }
        static Transform Destination(GameManager gm,PlayerController pc,int cmd) {
            if (cmd >= 70) return NearestPickup(pc,cmd-70);
            if (cmd == 35) return gm.RatCage != null && gm.RatCage.isActiveAndEnabled ? gm.RatCage.transform : null;
            if (cmd == 39) return pc is RatController ? gm.GetRatSpawnPoint() : gm.GetChefSpawnPoint();
            Transform nearest = null;
            float limit = float.MaxValue;
            if (cmd == 34) {
                foreach (var food in FindObjectsByType<RatEatable>(FindObjectsSortMode.None)) {
                    if (!Free(food) || food.IsPoisonedVar.Value) continue;
                    float d = Vector3.Distance(pc.transform.position,food.transform.position);
                    if (d < limit) { nearest = food.transform; limit = d; }
                }
            } else if (cmd==36 || cmd==37) {
                var goals = gm.GetCurrentGoals();
                if (goals.Count <= cmd-36) return null;
                var goal = goals[cmd-36];
                if (goal == GameGoal.OpenSafe) {
                    var obj = FindAnyObjectByType<SafeInteractable>();
                    if (obj != null && obj.IsSpawned && !obj.WasCrackedVar.Value) return obj.transform;
                }
                foreach (var target in HighlightIfActive.All) {
                    if (target == null || !target.isActiveAndEnabled || target.Goal != goal) continue;
                    float d = Vector3.Distance(pc.transform.position,target.transform.position);
                    if (d < limit) { nearest=target.transform; limit=d; }
                }
            }
            return nearest;
        }

        // Search the target and two rings around it. Use the live controller's
        // dimensions so that a rat-sized gap cannot be chosen for a chef.
        static bool Landing(PlayerController pc,Vector3 target,out Vector3 destination) {
            destination = target;
            var cc = pc.CharacterController;
            var bounds = cc.bounds;
            var ext = bounds.extents;
            float radius = Math.Max(ext.x,ext.z);
            if (radius <= 0 || ext.y < radius*.8f) return false;
            for (int i=0;i<17;i++) {
                double angle = i*Math.PI/4;
                float r = i==0 ? 0 : (radius+.24f)*(i<=8 ? 1 : 2);
                var point = target + new Vector3((float)Math.Cos(angle)*r,.35f,(float)Math.Sin(angle)*r);
                RaycastHit hit;
                if (!Physics.Raycast(point,Vector3.down,out hit,3f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)
                    || hit.normal.y < .72f || hit.collider.GetComponentInParent<PlayerController>() != null ||
                    hit.collider.GetComponentInParent<PickUpInteractable>() != null) continue;
                var center = hit.point + Vector3.up*(ext.y+.04f);
                var half = Vector3.up*Math.Max(0,ext.y-radius);
                if (Physics.CheckCapsule(center-half,center+half,radius,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)) continue;
                destination = center - (bounds.center-cc.transform.position);
                return true;
            }
            return false;
        }
        int Travel(GameManager gm,PlayerController pc,int cmd) {
            if (traveler != pc) { waypoints=0; traveler=pc; }
            var cc = pc.CharacterController;
            if (cc == null || !cc.enabled) return -19;
            Vector3 current = cc.transform.position;
            if (cmd==30) { home=current; waypoints |= 1; return 0; }
            var nt = cc.GetComponent<NetworkTransform>();
            if (nt == null || !nt.CanCommitToTransform) return -28;
            Vector3 target;
            if (cmd==31 || cmd==32) {
                if ((waypoints & (cmd==31 ? 1 : 2)) == 0) return -29;
                target = cmd==31 ? home : back;
            } else if (cmd==33) {
                if (GameCamera.instance == null || GameCamera.instance.Cam == null) return -30;
                var cam = GameCamera.instance.Cam.transform;
                RaycastHit hit;
                if (!Physics.Raycast(cam.position,cam.forward,out hit,Range(),Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore) ||
                    hit.collider.GetComponentInParent<PlayerController>() != null) return -30;
                target = hit.point;
            } else {
                var point = Destination(gm,pc,cmd);
                if (point == null) return -31;
                target = point.position;
            }
            Vector3 landing;
            if (!Landing(pc,target,out landing)) return -32;
            var rat = pc as RatController;
            var rotation = rat != null && rat.FirstPersonCameraPosition != null ?
                rat.FirstPersonCameraPosition.rotation : cc.transform.rotation;
            try { pc.TeleportTo(landing,rotation); }
            finally { if (cc != null) cc.enabled = true; }
            if (Vector3.Distance(cc.transform.position,landing) > .20f) return -33;
            back=current;
            waypoints |= 2;
            return 0;
        }
    }
}
