// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace RatTrainer {
    public sealed partial class Explore {
        // Bits 8..14 hold the shared distance. Bits 18..22 hold the danger radius.
        const int Radar = 128, Traps = 1<<15, Alert = 1<<16, Reticle = 1<<17;
        const int ScoutMask = Radar|Traps|Alert|Reticle;
        const int AllFeatures = 127|ScoutMask;
        const int RatDot=1, ChefDot=2, TrapDot=3, GoalDot=4, FoodDot=5, ToxicDot=6;
        static volatile string report = "{}";
        static readonly string[] Colors = {"红","蓝","绿","紫"};
        static readonly string[] Directions = {"前方","右前","右侧","右后","后方","左后","左侧","左前"};
        readonly StringBuilder buffer = new StringBuilder(640);
        readonly string[] hints = new string[2];
        readonly List<Dot> dots = new List<Dot>(64);
        struct Dot { public int kind,x,y; }
        ElectricalBox cables;
        Computer computer;
        PhoneInteractable phone;
        ExtinguishCandlesGoal candles;
        Mousetrap[] traps;
        ShockTrap[] electric;
        string danger;
        float nearestHazard;
        Vector3 facing;
        static Texture2D dial;

        // Immutable copy published by Unity's main thread. No Unity API in this accessor.
        public static string Report() {
            return Fresh() && (options & (Radar|Alert|Goals|Traps)) != 0 ? report : "{}";
        }
        static bool Digits(string s) {
            if (String.IsNullOrEmpty(s) || s.Length>16) return false;
            foreach (char c in s) if (c<'0' || c>'9') return false;
            return true;
        }
        internal static string SumHint(string line) {
            if (String.IsNullOrEmpty(line) || line.Length>32) return null;
            string[] parts = line.Replace(" ","").Split('+','=');
            if (parts.Length!=3 || parts[2]!="?" || !Digits(parts[0]) || !Digits(parts[1]) ||
                parts[0].Length>2 || parts[1].Length>2) return null;
            return "电脑   "+parts[0]+" + "+parts[1]+" = "+(int.Parse(parts[0])+int.Parse(parts[1]));
        }
        string HintFor(GameGoal goal,bool scan) {
            switch (goal) {
                case GameGoal.OpenSafe: return safeText;
                case GameGoal.ChewCables:
                    if (cables==null && scan) cables=FindAnyObjectByType<ElectricalBox>();
                    if (cables==null || !cables.IsSpawned || cables.Puzzles==null ||
                        (uint)cables.PuzzleIndexVar.Value >= cables.Puzzles.Count || cables.CurrentPuzzle==null) break;
                    var order=cables.CurrentPuzzle.Sequence;
                    int first=cables.CurrentCableIndexVar.Value;
                    if (order==null || (uint)first>=order.Count) break;
                    string result="剪线   ";
                    for (int i=first;i<Math.Min(first+6,order.Count);i++) {
                        int color=(int)order[i];
                        if ((uint)color>=Colors.Length) return null;
                        result+=(i==first?"":" → ")+Colors[color];
                    }
                    return result;
                case GameGoal.HackComputer:
                    if (computer==null && scan) computer=FindAnyObjectByType<Computer>();
                    if (computer!=null && computer.IsSpawned && !computer.IsCompletedVar.Value)
                        return SumHint(computer.PuzzleTextVar.Value.ToString());
                    break;
                case GameGoal.PrankCall:
                    if (phone==null && scan) phone=FindAnyObjectByType<PhoneInteractable>();
                    if (phone!=null && phone.IsSpawned && Digits(phone.WantedNumber) && !phone.IsCompletedVar.Value)
                        return "电话   "+phone.WantedNumber;
                    break;
                case GameGoal.ExtinguishCandles:
                    if (candles==null && scan) candles=FindAnyObjectByType<ExtinguishCandlesGoal>();
                    if (candles!=null && candles.IsSpawned && GameDifficultySettings.Current!=null)
                        return "蜡烛   "+candles.CandlesExtinguishedVar.Value+" / "+candles.RequiredAmount;
                    break;
            }
            return null;
        }
        void Track(Vector3 point,int kind,string label) {
            var delta=point-origin;
            float d=Vector3.Distance(point,origin);
            float x=delta.x*facing.z-delta.z*facing.x;
            float y=-delta.x*facing.x-delta.z*facing.z;
            if ((options & Alert)!=0 && (kind==TrapDot || kind==ChefDot) && d<=nearestHazard) {
                nearestHazard=d;
                int sector=((int)Math.Round(Math.Atan2(x,-y)*4/Math.PI)+8)%8;
                danger=Directions[sector]+"   "+label+"   "+d.ToString("0.0")+"米";
            }
            if ((options & Radar)==0 || dots.Count>=64 || d>Range()) return;
            dots.Add(new Dot{kind=kind,x=(int)Math.Round(x*100/Range()),y=(int)Math.Round(y*100/Range())});
        }
        void ScanHazards(bool scan) {
            if ((options & (Traps|Radar|Alert))==0) return;
            if (scan) {
                traps=FindObjectsByType<Mousetrap>(FindObjectsSortMode.None);
                electric=FindObjectsByType<ShockTrap>(FindObjectsSortMode.None);
            }
            if (traps!=null) foreach (var t in traps) try {
                if (t==null || !t.IsSpawned || !t.isActiveAndEnabled || t.HasTriggeredVar.Value ||
                    (t.Pickup!=null && t.Pickup.HeldBy!=null)) continue;
                Track(t.transform.position,TrapDot,"捕鼠夹");
                if ((options & Traps)!=0) Add(t.transform,"捕鼠夹",warning,Traps);
            } catch (Exception) { nextScan=0; }
            if (electric!=null) foreach (var t in electric) try {
                if (t==null || !t.IsSpawned || !t.isActiveAndEnabled || !t.HasChargeVar.Value) continue;
                Track(t.transform.position,TrapDot,"电击陷阱");
                if ((options & Traps)!=0) Add(t.transform,"电击陷阱",warning,Traps);
            } catch (Exception) { nextScan=0; }
        }
        void ScanPlayers(GameManager gm,PlayerController local) {
            if ((options & (Radar|Alert))==0) return;
            foreach (var pc in gm.AllPlayerControllers) try {
                if (pc==null || pc==local || !pc.isActiveAndEnabled || !pc.IsSpawned) continue;
                var rat=pc as RatController;
                if (rat!=null && rat.RatStateVar.Value!=RatController.RatState.Dead)
                    Track(pc.transform.position,RatDot,"老鼠");
                if (pc is ChefController) Track(pc.transform.position,ChefDot,"厨师");
            } catch (Exception) { nextScan=0; }
        }
        void BeginScan(GameManager gm,PlayerController local,bool scan) {
            hints[0]=hints[1]=danger=null;
            dots.Clear();
            nearestHazard=Mathf.Clamp((options>>18)&31,2,25);
            var cam=GameCamera.instance;
            var direction=cam!=null && cam.Cam!=null ? cam.Cam.transform.forward : local.transform.forward;
            facing=Vector3.ProjectOnPlane(direction,Vector3.up).normalized;
            if (facing.sqrMagnitude<.1f) facing=Vector3.ProjectOnPlane(local.transform.forward,Vector3.up).normalized;
            try { ScanPlayers(gm,local); } catch (Exception) { nextScan=0; }
            try { ScanHazards(scan); } catch (Exception) { nextScan=0; }
        }
        void Publish() {
            if ((options & (Radar|Goals|Traps|Alert))==0) { report="{}"; return; }
            // Only fixed labels, validated digits and numeric coordinates go into the snapshot.
            buffer.Length=0;
            buffer.Append("{\"tasks\":").Append(details).Append(",\"hints\":[\"").Append(hints[0])
                .Append("\",\"").Append(hints[1]).Append("\"],\"alert\":\"").Append(danger).Append("\",\"dots\":[");
            for (int i=0;i<dots.Count;i++) {
                if (i>0) buffer.Append(',');
                var pt=dots[i];
                buffer.Append('[').Append(pt.kind).Append(',').Append(pt.x).Append(',').Append(pt.y).Append(']');
            }
            report=buffer.Append("]}").ToString();
        }

        // Bake the rings once and reuse the same texture for every repaint.
        static Texture2D Compass() {
            if (dial!=null) return dial;
            const int size=256;
            Color[] pixels=new Color[size*size];
            for (int y=0;y<size;y++) for(int x=0;x<size;x++) {
                float dx=x-127.5f,dy=y-127.5f;
                double r=Math.Sqrt(dx*dx+dy*dy);
                if (r>127) continue;
                bool line=r>125 || Math.Abs(r-63)<.75 || Math.Abs(dx)<1 || Math.Abs(dy)<1;
                bool cone=dy>Math.Abs(dx)*1.6f;
                pixels[y*size+x]=line ? new Color(.85f,.85f,.85f,.55f) :
                    (cone ? new Color(.23f,.23f,.23f,.82f) : new Color(.04f,.04f,.04f,.74f));
            }
            dial=new Texture2D(size,size);
            dial.SetPixels(pixels);
            dial.Apply(true,true);
            return dial;
        }
        static void Bar(float x,float y,float w,float h,Color tint) {
            GUI.color=tint;
            GUI.DrawTexture(new Rect(x,y,w,h),Texture2D.whiteTexture);
        }
        void DrawScope(float h) {
            float cx=Screen.width*.5f,cy=Screen.height*.5f;
            if ((options & Reticle)!=0) {
                Bar(cx-7,cy-1.5f,14,3,ink); Bar(cx-1.5f,cy-7,3,14,ink);
                Bar(cx-6,cy-.5f,12,1,neutral); Bar(cx-.5f,cy-6,1,12,neutral);
                occupied.Add(new Rect(cx-16,cy-16,32,32));
            }
            if ((options & Radar)!=0) {
                float size=Mathf.Clamp(Screen.height/6,124,240);
                float left=Screen.width-size-22,top=22,r=size*.5f;
                var area=new Rect(left,top,size,size);
                occupied.Add(area);
                GUI.color=Color.white;
                GUI.DrawTexture(area,Compass());
                for(int i=dots.Count-1;i>=0;i--) {
                    Dot d=dots[i];
                    float x=left+r+(r-6)*d.x/100,y=top+r+(r-6)*d.y/100;
                    if (d.kind==TrapDot || d.kind==ToxicDot) {
                        Bar(x-4,y-1,8,2,neutral);Bar(x-1,y-4,2,8,neutral);
                    } else if (d.kind==ChefDot) {
                        Bar(x-5,y-5,10,10,neutral); Bar(x-2,y-2,4,4,ink);
                    } else if (d.kind==GoalDot) {
                        Bar(x-2,y-5,4,10,neutral);
                    } else {
                        float n=d.kind==RatDot ? 6 : 3;
                        Bar(x-n/2,y-n/2,n,n,d.kind==RatDot?neutral:muted);
                    }
                }
                Bar(left+r-3,top+r-3,6,6,neutral);
                Bar(left+r-1,top+r-7,2,6,neutral);
            }
            if ((options & Alert)!=0 && danger!=null) {
                float w=style.fontSize*15;
                Badge(new Rect(cx-w/2,cy+48,w,h),w,h,danger,warning);
            }
        }
    }
}
