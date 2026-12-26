// SPDX-License-Identifier: GPL-3.0-only
'use strict';
/*
 * Rat Game Trainer - Frida agent (injected into "Rat Game.exe")
 * Resolves everything at runtime through the Mono embedding API:
 *   GameManager.instance (static) -> AllPlayerControllers -> controlled PlayerController
 *   -> RatController / ChefController fields & NetworkVariable<T>.m_InternalValue
 * No hard-coded addresses or offsets; works across game builds as long as field names exist.
 */

var LOG_PREFIX = '[RatTrainer] ';
function log(msg) {
  try { send({ type: 'log', msg: String(msg) }); } catch (e) {}
}

/* ------------------------------------------------------------------ */
/* Mono API                                                            */
/* ------------------------------------------------------------------ */
var MOD = null, A = null, domain = null, gameImage = null;
var STR = {};
function cs(s) {
  if (!STR[s]) STR[s] = Memory.allocUtf8String(s);
  return STR[s];
}

function resolveMono() {
  if (A) return;
  var mods = Process.enumerateModules();
  var mod = null;
  for (var i = 0; i < mods.length; i++) {
    var n = mods[i].name.toLowerCase();
    if (n.indexOf('mono-2.0') === 0 || (n.indexOf('mono') === 0 && n.slice(-4) === '.dll')) { mod = mods[i]; break; }
  }
  if (!mod) throw new Error('未找到 Mono 运行时模块 (mono-2.0-bdwgc.dll)');
  MOD = mod;

  var need = ['mono_get_root_domain', 'mono_thread_attach', 'mono_domain_assembly_open',
    'mono_assembly_get_image', 'mono_class_from_name', 'mono_class_get_field_from_name',
    'mono_class_get_parent', 'mono_field_get_offset', 'mono_class_vtable',
    'mono_vtable_get_static_field_data', 'mono_class_get_name', 'mono_object_get_class',
    'mono_class_get_method_from_name', 'mono_runtime_invoke', 'mono_object_unbox',
    'mono_array_addr_with_size'];
  var ex = {};
  for (var j = 0; j < need.length; j++) {
    var addr = mod.findExportByName(need[j]);
    if (!addr) throw new Error('Mono 缺少导出函数 ' + need[j]);
    ex[need[j]] = addr;
  }
  function F(n, ret, args) { return new NativeFunction(ex[n], ret, args); }
  A = {
    getRootDomain: F('mono_get_root_domain', 'pointer', []),
    threadAttach: F('mono_thread_attach', 'pointer', ['pointer']),
    domainAssemblyOpen: F('mono_domain_assembly_open', 'pointer', ['pointer', 'pointer']),
    assemblyGetImage: F('mono_assembly_get_image', 'pointer', ['pointer']),
    classFromName: F('mono_class_from_name', 'pointer', ['pointer', 'pointer', 'pointer']),
    classGetField: F('mono_class_get_field_from_name', 'pointer', ['pointer', 'pointer']),
    classGetParent: F('mono_class_get_parent', 'pointer', ['pointer']),
    fieldOffset: F('mono_field_get_offset', 'int', ['pointer']),
    classVtable: F('mono_class_vtable', 'pointer', ['pointer', 'pointer']),
    vtableStatic: F('mono_vtable_get_static_field_data', 'pointer', ['pointer']),
    className: F('mono_class_get_name', 'pointer', ['pointer']),
    objectGetClass: F('mono_object_get_class', 'pointer', ['pointer']),
    classGetMethod: F('mono_class_get_method_from_name', 'pointer', ['pointer', 'pointer', 'int']),
    runtimeInvoke: F('mono_runtime_invoke', 'pointer', ['pointer', 'pointer', 'pointer', 'pointer']),
    objectUnbox: F('mono_object_unbox', 'pointer', ['pointer']),
    arrayAddr: F('mono_array_addr_with_size', 'pointer', ['pointer', 'int', 'uint64'])
  };
}

var initialized = false;
var initError = '';
function init() {
  if (initialized) return;
  resolveMono();
  domain = A.getRootDomain();
  if (domain.isNull()) throw new Error('mono_get_root_domain 返回空');
  A.threadAttach(domain);

  var exePath = Process.mainModule.path.replace(/\\/g, '/');
  var dir = exePath.substring(0, exePath.lastIndexOf('/'));
  var candidates = [
    dir + '/Rat Game_Data/Managed/Assembly-CSharp.dll',
    dir + '/rat game_Data/Managed/Assembly-CSharp.dll'
  ];
  var asm = null, used = '';
  for (var i = 0; i < candidates.length; i++) {
    try {
      var a = A.domainAssemblyOpen(domain, cs(candidates[i]));
      if (a && !a.isNull()) { asm = a; used = candidates[i]; break; }
    } catch (e) {}
  }
  if (!asm) throw new Error('无法加载游戏程序集 Assembly-CSharp.dll（路径: ' + candidates[0] + '）');
  gameImage = A.assemblyGetImage(asm);
  if (gameImage.isNull()) throw new Error('mono_assembly_get_image 返回空');

  schema = buildSchema();
  initialized = true;
  log('Mono 已挂载，程序集: ' + used + '，字段解析完成');
}

/* ------------------------------------------------------------------ */
/* Memory helpers                                                      */
/* ------------------------------------------------------------------ */
/* NOTE: Process.findRangeByAddress costs ~37ms per call on Windows, so it must
 * never be used in the per-tick hot path. Validity is checked with inexpensive
 * alignment checks plus try/catch around the memory reads. */
function looksLikeObj(p) {
  if (!p || p.isNull()) return false;
  if (p.toUInt32() % 8 !== 0) return false;
  try {
    var k = p.readPointer();
    if (k.isNull() || k.toUInt32() % 8 !== 0) return false;
    return true;
  } catch (e) { return false; }
}

var classCache = {};
function getClass(ns, name) {
  var key = ns + '|' + name;
  if (Object.prototype.hasOwnProperty.call(classCache, key)) return classCache[key];
  var c = A.classFromName(gameImage, cs(ns), cs(name));
  if (!c.isNull()) classCache[key] = c;
  return c;
}

var fieldCache = {};
function foff(cls, name) {
  if (!cls || cls.isNull()) return -1;
  var key = cls.toString() + '|' + name;
  if (Object.prototype.hasOwnProperty.call(fieldCache, key)) return fieldCache[key];
  var c = cls;
  for (var depth = 0; depth < 24 && c && !c.isNull(); depth++) {
    var f = A.classGetField(c, cs(name));
    if (f && !f.isNull()) {
      var off = A.fieldOffset(f);
      fieldCache[key] = off;
      return off;
    }
    try { c = A.classGetParent(c); } catch (e) { c = null; }
  }
  fieldCache[key] = -1;
  return -1;
}

function classNameOf(obj) {
  try {
    var cls = A.objectGetClass(obj);
    if (cls.isNull()) return '';
    var n = A.className(cls);
    return n.isNull() ? '' : n.readUtf8String();
  } catch (e) { return ''; }
}

function readBool(obj, off) {
  if (off < 0 || !obj) return false;
  try { return obj.add(off).readU8() !== 0; } catch (e) { return false; }
}
function readFloat(obj, off) {
  if (off < 0 || !obj) return NaN;
  try { return obj.add(off).readFloat(); } catch (e) { return NaN; }
}
function readS32(obj, off) {
  if (off < 0 || !obj) return 0;
  try { return obj.add(off).readS32(); } catch (e) { return 0; }
}
function writeFloat(obj, off, v) {
  if (off < 0 || !obj) return;
  try { obj.add(off).writeFloat(v); } catch (e) {}
}
function writeU8(obj, off, v) {
  if (off < 0 || !obj) return;
  try { obj.add(off).writeU8(v); } catch (e) {}
}

/* ------------------------------------------------------------------ */
/* Schema (all runtime-resolved)                                       */
/* ------------------------------------------------------------------ */
var schema = null;
function buildSchema() {
  var GM = getClass('', 'GameManager');
  var PC = getClass('', 'PlayerController');
  var RAT = getClass('', 'RatController');
  var CHEF = getClass('', 'ChefController');
  var RMS = getClass('', 'RatMovementSettings');
  var CAM = getClass('', 'GameCamera');
  if (!GM || GM.isNull()) throw new Error('Assembly-CSharp 中找不到 GameManager');

  var s = {
    GM: GM, PC: PC, RAT: RAT, CHEF: CHEF, RMS: RMS, CAM: CAM,
    gm: {
      instance: foff(GM, 'instance'),
      state: foff(GM, 'CurrentGameState'),
      result: foff(GM, 'CurrentGameResult'),
      test: foff(GM, 'InTestModeVar'),
      cage: foff(GM, 'CageOpenTimeVar'),
      rating: foff(GM, 'RestaurantRatingVar'),
      mode: foff(GM, 'GameModeVar'),
      visibility: foff(GM, 'LobbyVisibilityVar'),
      players: foff(GM, 'AllPlayerControllers'),
      rats: foff(GM, 'RatControllers'),
      chefs: foff(GM, 'ChefControllers'),
      isServer: foff(GM, '<IsServer>k__BackingField'),
      isHost: foff(GM, '<IsHost>k__BackingField')
    },
    pc: {
      isOwner: foff(PC, '<IsOwner>k__BackingField'),
      ctrl: foff(PC, 'ControllingClientIdVar'),
      netObjId: foff(PC, '<NetworkObjectId>k__BackingField'),
      netBehId: foff(PC, '<NetworkBehaviourId>k__BackingField')
    },
    rat: {
      health: foff(RAT, 'Health'),
      isPoisoned: foff(RAT, 'IsPoisoned'),
      poisonTimer: foff(RAT, 'PoisonTimer'),
      stunTimer: foff(RAT, 'StunTimer'),
      hunger: foff(RAT, 'HungerAmountVar'),
      sprint: foff(RAT, 'SprintAmountVar'),
      state: foff(RAT, 'RatStateVar'),
      movement: foff(RAT, 'Movement'),
      interact: foff(RAT, 'MaxInteractDistance'),
      velocity: foff(RAT, 'Velocity'),
      wasDropped: foff(RAT, 'wasDroppedByChef')
    },
    move: {
      maxSpeed: foff(RMS, 'MaxSpeed'),
      acceleration: foff(RMS, 'Acceleration'),
      sprintAcceleration: foff(RMS, 'SprintAcceleration'),
      gravity: foff(RMS, 'Gravity'),
      carry: foff(RMS, 'HoldingObjectAccelerationRatio'),
      jump: foff(RMS, 'JumpStrength'),
      airAccel: foff(RMS, 'AirAcceleration'),
      bob: foff(RMS, 'MoveBobAmplitude'),
      landBob: foff(RMS, 'CameraLandBob'),
      jumpBob: foff(RMS, 'CameraJumpBob')
    },
    chef: {
      acceleration: foff(CHEF, 'Acceleration'),
      crouchAcceleration: foff(CHEF, 'CrouchAcceleration'),
      maxGrab: foff(CHEF, 'MaxGrabDistance'),
      gravity: foff(CHEF, 'Gravity'),
      velocity: foff(CHEF, 'Velocity')
    },
    cam: {
      instance: foff(CAM, 'instance'),
      rat: foff(CAM, 'FirstPersonRatFov'),
      sprint: foff(CAM, 'FirstPersonSprintingRatFov'),
      chef: foff(CAM, 'ChefFov'),
      sensitivity: foff(CAM, 'FirstPersonSensitivity'),
      follow: foff(CAM, 'FollowDistance'),
      freeSpeed: foff(CAM, 'FreeModeMoveSpeed'),
      third: foff(CAM, 'RatFov'),
      free: foff(CAM, 'FreeModeFov'),
      inFreeMode: foff(CAM, 'InFreeMode')
    }
  };

  var missing = [];
  function req(v, name) { if (v === undefined || v < 0) missing.push(name); }
  req(s.gm.instance, 'GameManager.instance');
  req(s.gm.state, 'GameManager.CurrentGameState');
  req(s.gm.players, 'GameManager.AllPlayerControllers');
  req(s.gm.rats, 'GameManager.RatControllers');
  req(s.gm.isServer, 'NetworkBehaviour.IsServer');
  req(s.rat.health, 'RatController.Health');
  req(s.rat.hunger, 'RatController.HungerAmountVar');
  req(s.rat.sprint, 'RatController.SprintAmountVar');
  req(s.rat.state, 'RatController.RatStateVar');
  req(s.rat.movement, 'RatController.Movement');
  req(s.move.maxSpeed, 'RatMovementSettings.MaxSpeed');
  if (missing.length) throw new Error('字段解析失败: ' + missing.join(', '));
  return s;
}

/* ------------------------------------------------------------------ */
/* Managed object access                                               */
/* ------------------------------------------------------------------ */
var gmStaticPtr = null, camStaticPtr = null;
function gmInstance() {
  var G = schema.gm;
  if (G.instance < 0) return null;
  try {
    if (!gmStaticPtr) gmStaticPtr = A.vtableStatic(A.classVtable(domain, schema.GM));
    if (!gmStaticPtr || gmStaticPtr.isNull()) return null;
    var p = gmStaticPtr.add(G.instance).readPointer();
    return (p.isNull() || !looksLikeObj(p)) ? null : p;
  } catch (e) { return null; }
}

var nvOffCache = {};
function nvValuePtr(nv) {
  if (!looksLikeObj(nv)) return null;
  try {
    var cls = A.objectGetClass(nv);
    var key = cls.toString();
    var off = nvOffCache[key];
    if (off === undefined) {
      off = foff(cls, 'm_InternalValue');
      nvOffCache[key] = off;
    }
    if (off < 0) return null;
    return nv.add(off);
  } catch (e) { return null; }
}
function nvAt(obj, off) {
  if (off < 0 || !obj) return null;
  try {
    var p = obj.add(off).readPointer();
    return (p.isNull() || !looksLikeObj(p)) ? null : p;
  } catch (e) { return null; }
}
function nvReadFloat(nv) { var p = nvValuePtr(nv); return p ? p.readFloat() : NaN; }
function nvReadS32(nv) { var p = nvValuePtr(nv); return p ? p.readS32() : 0; }
function nvWriteFloat(nv, v) { var p = nvValuePtr(nv); if (p) p.writeFloat(v); }
function nvWriteS32(nv, v) { var p = nvValuePtr(nv); if (p) p.writeS32(v); }
function nvWriteU8(nv, v) { var p = nvValuePtr(nv); if (p) p.writeU8(v); }

function readList(listPtr) {
  var out = [];
  if (!looksLikeObj(listPtr)) return out;
  var cls = A.objectGetClass(listPtr);
  if (cls.isNull()) return out;
  var oItems = foff(cls, '_items');
  var oSize = foff(cls, '_size');
  if (oItems < 0 || oSize < 0) return out;
  var items, size;
  try {
    items = listPtr.add(oItems).readPointer();
    size = listPtr.add(oSize).readS32();
  } catch (e) { return out; }
  if (!looksLikeObj(items) || size <= 0 || size > 2048) return out;

  function attempt(fn) {
    var arr = [];
    for (var i = 0; i < size; i++) {
      try {
        var p = fn(i).readPointer();
        if (looksLikeObj(p)) arr.push(p);
      } catch (e) {}
    }
    return arr;
  }
  var res = attempt(function (i) { return A.arrayAddr(items, 8, i); });
  if (res.length < size) {
    var alt = attempt(function (i) { return items.add(0x20 + i * 8); });
    if (alt.length > res.length) res = alt;
  }
  return res;
}

var excBuf = null;
function ensureExc() {
  if (!excBuf) { excBuf = Memory.alloc(8); }
  excBuf.writePointer(NULL);
  return excBuf;
}

var isControlledMethod; // undefined = not resolved yet, null = missing
function getIsControlledMethod() {
  if (isControlledMethod !== undefined) return isControlledMethod;
  try {
    var m = A.classGetMethod(schema.PC, cs('get_IsControlled'), 0);
    isControlledMethod = (m && !m.isNull()) ? m : null;
  } catch (e) { isControlledMethod = null; }
  return isControlledMethod;
}

/* Calls the game's own PlayerController.get_IsControlled (matches GameManager logic). */
function isControlledPlayer(player) {
  var getter = getIsControlledMethod();
  if (getter) {
    try {
      var exc = ensureExc();
      var res = A.runtimeInvoke(getter, player, NULL, exc);
      if (res && !res.isNull() && exc.readPointer().isNull()) {
        var boxed = A.objectUnbox(res);
        if (boxed && !boxed.isNull()) return boxed.readU8() !== 0;
      }
    } catch (e) {}
  }
  // fallback: NetworkBehaviour.IsOwner backing field
  return readBool(player, schema.pc.isOwner);
}

/* ------------------------------------------------------------------ */
/* Info gathering                                                      */
/* ------------------------------------------------------------------ */
var STATE_NAMES = ['主菜单', '大厅', '加载中', '对局中', '结算中', '计分板'];
var ROLE_NAMES = { RatController: '老鼠', ChefController: '厨师', GhostController: '幽灵' };

function readInfo(gm) {
  var info = {
    gm: gm, isServer: false, isHost: false, state: -1, stateName: '未进入游戏',
    local: null, role: '', roleName: '—', localKey: '',
    hp: null, hunger: null, sprint: null, ratState: null,
    counts: { players: 0, rats: 0, chefs: 0 }
  };
  if (!gm) return info;
  var G = schema.gm;
  info.state = nvReadS32(nvAt(gm, G.state));
  info.stateName = STATE_NAMES[info.state] || ('未知(' + info.state + ')');
  info.isServer = readBool(gm, G.isServer);
  info.isHost = readBool(gm, G.isHost);

  var players = readList(gm.add(G.players).readPointer());
  var rats = readList(gm.add(G.rats).readPointer());
  var chefs = readList(gm.add(G.chefs).readPointer());
  info.counts = { players: players.length, rats: rats.length, chefs: chefs.length };

  var local = null;
  for (var i = 0; i < players.length; i++) {
    if (isControlledPlayer(players[i])) { local = players[i]; break; }
  }
  if (!local) {
    for (var j = 0; j < players.length; j++) {
      if (readBool(players[j], schema.pc.isOwner)) { local = players[j]; break; }
    }
  }
  info.local = local;
  if (local) {
    info.role = classNameOf(local);
    info.roleName = ROLE_NAMES[info.role] || (info.role || '—');
    info.localKey = local.toString() + ':' + info.role;
    if (info.role === 'RatController') {
      info.hp = readFloat(local, schema.rat.health);
      var h = nvReadFloat(nvAt(local, schema.rat.hunger));
      var sp = nvReadFloat(nvAt(local, schema.rat.sprint));
      info.hunger = isNaN(h) ? null : h;
      info.sprint = isNaN(sp) ? null : sp;
      info.ratState = nvReadS32(nvAt(local, schema.rat.state));
      info.ratPtr = local;
    } else if (info.role === 'ChefController') {
      info.chefPtr = local;
    }
  }
  return info;
}

/* ------------------------------------------------------------------ */
/* Cheat state                                                         */
/* ------------------------------------------------------------------ */
function defaultCfg() {
  return {
    rat_hunger: false, rat_god: false, rat_sprint: false,
    carry:false, sensitivity:1, follow_dist:1, free_speed:1, air_control:1,
    rat_speed: 1.0, rat_interact: 1.0,
    chef_speed: 1.0, chef_grab: 1.0,
    test_mode: false, cage_instant: false, flight: false,
    fly_rate: 1, fly_smooth: true, fly_boost: true, rat_jump: 1, steady: false,
    rat_fov: 0, chef_fov: 0, third_fov: 0, free_fov: 0
  };
}
var cfg = defaultCfg();
var lastCfgAt = Date.now();
var firstCfgSeen = false;

function num(v, lo, hi, dflt) {
  v = Number(v);
  if (!isFinite(v)) return dflt;
  if (v < lo) v = lo;
  if (v > hi) v = hi;
  return v;
}
function sanitizeCfg(raw) {
  raw = raw || {};
  return {
    rat_hunger: !!raw.rat_hunger, rat_god: !!raw.rat_god, rat_sprint: !!raw.rat_sprint,
    carry:!!raw.carry, sensitivity:num(raw.sensitivity,.25,2,1), follow_dist:num(raw.follow_dist,.5,3,1),
    free_speed:num(raw.free_speed,.25,5,1), air_control:num(raw.air_control,.25,3,1),
    rat_speed: num(raw.rat_speed, 1.0, 5.0, 1.0),
    rat_interact: num(raw.rat_interact, 1.0, 5.0, 1.0),
    chef_speed: num(raw.chef_speed, 1.0, 5.0, 1.0),
    chef_grab: num(raw.chef_grab, 1.0, 5.0, 1.0),
    test_mode: !!raw.test_mode, cage_instant: !!raw.cage_instant, flight: !!raw.flight,
    fly_rate: num(raw.fly_rate, 0.25, 3, 1), fly_smooth: raw.fly_smooth !== false,
    fly_boost: raw.fly_boost !== false, rat_jump: num(raw.rat_jump, 1, 3, 1),
    steady: !!raw.steady, rat_fov: num(raw.rat_fov, 0, 115, 0),
    chef_fov: num(raw.chef_fov, 0, 115, 0), third_fov: num(raw.third_fov, 0, 90, 0),
    free_fov: num(raw.free_fov, 0, 100, 0)
  };
}
function cfgActive(c) {
  return c.carry || c.sensitivity!==1 || c.follow_dist!==1 || c.free_speed!==1 || c.air_control!==1 || c.rat_jump > 1 || c.steady || c.rat_fov || c.chef_fov || c.third_fov || c.free_fov ||
    c.rat_hunger || c.rat_god || c.rat_sprint || c.test_mode || c.cage_instant || c.flight ||
    c.rat_speed > 1.0001 || c.rat_interact > 1.0001 || c.chef_speed > 1.0001 || c.chef_grab > 1.0001;
}

/* snapshots: key -> {obj, off, orig} */
var snaps = {};
function scaleField(keyPrefix, obj, off, mult) {
  if (off < 0 || !obj) return;
  var key = keyPrefix + '|' + obj.toString() + '|' + off;
  if (!isFinite(mult) || mult<=0 || Math.abs(mult-1)<.0001) {
    var s = snaps[key];
    if (s) {
      try { writeFloat(s.obj, off, s.orig); } catch (e) {}
      delete snaps[key];
    }
    return;
  }
  var snap = snaps[key];
  if (!snap) {
    var orig = readFloat(obj, off);
    if (!isFinite(orig) || orig === 0) return;
    snap = { obj: obj, off: off, orig: orig };
    snaps[key] = snap;
  }
  writeFloat(obj, off, snap.orig * mult);
}
function restoreAllSnaps() {
  for (var k in snaps) {
    if (!Object.prototype.hasOwnProperty.call(snaps, k)) continue;
    var s = snaps[k];
    try { writeFloat(s.obj, s.off, s.orig); } catch (e) {}
    delete snaps[k];
  }
}
function restoreByPrefix(prefix) {
  for (var k in snaps) {
    if (!Object.prototype.hasOwnProperty.call(snaps, k)) continue;
    if (k.indexOf(prefix) !== 0) continue;
    var s = snaps[k];
    try { writeFloat(s.obj, s.off, s.orig); } catch (e) {}
    delete snaps[k];
  }
}
/* Temporarily override a float field; restore the original when inactive. */
function overrideFloat(keyPrefix, obj, off, value, active) {
  if (off < 0 || !obj) return;
  var key = keyPrefix + '|' + obj.toString() + '|' + off;
  if (!active) {
    var s0 = snaps[key];
    if (s0) {
      try { writeFloat(s0.obj, off, s0.orig); } catch (e) {}
      delete snaps[key];
    }
    return;
  }
  var snap = snaps[key];
  if (!snap) {
    var orig = readFloat(obj, off);
    if (!isFinite(orig)) return;
    snap = { obj: obj, off: off, orig: orig };
    snaps[key] = snap;
  }
  writeFloat(obj, off, value);
}

/* ---------------- 飞行 (flight) ---------------- */
var user32GetAsync = undefined; // undefined = unresolved, null = unavailable
function keyDownVk(vk) {
  try {
    if (user32GetAsync === undefined) {
      var u = Process.findModuleByName('user32.dll');
      var addr = u ? u.findExportByName('GetAsyncKeyState') : null;
      user32GetAsync = addr ? new NativeFunction(addr, 'int16', ['int']) : null;
    }
    if (!user32GetAsync) return false;
    return (user32GetAsync(vk) & 0x8000) !== 0;
  } catch (e) { return false; }
}
// CharacterController.Move consumes displacement per physics step, not metres/second.
var lift = 0, lastLift = 0, flying = null;
var foreground = null, windowPid = null, pidBuf = null;
function inGameWindow() {
  try {
    if (!foreground) {
      var mod = Process.findModuleByName('user32.dll');
      foreground = new NativeFunction(mod.getExportByName('GetForegroundWindow'), 'pointer', []);
      windowPid = new NativeFunction(mod.getExportByName('GetWindowThreadProcessId'), 'uint', ['pointer', 'pointer']);
      pidBuf = Memory.alloc(4);
    }
    return !!windowPid(foreground(), pidBuf) && pidBuf.readU32() === Process.id;
  } catch (_) { return false; }
}
function flyStep() {
  if (!flying) return;
  if (!cfg.flight || Date.now() - lastCfgAt > 4000) { stopFlight(); return; }
  var now = Date.now(), dt = Math.min(50, Math.max(1, now - lastLift));
  lastLift = now;
  var active = inGameWindow();
  var axis = active ? Number(keyDownVk(0x20)) - Number(keyDownVk(0x11)) : 0;
  var boost = axis && cfg.fly_boost && keyDownVk(0x10);
  var target = axis * 0.075 * cfg.fly_rate * (boost ? 1.8 : 1);
  if (!active || !cfg.fly_smooth) lift = target;
  else lift += (target - lift) * (1 - Math.exp(-dt / (axis ? 85 : 32)));
  if (Math.abs(lift) < 0.001) lift = 0;
  writeFloat(flying.obj, flying.off, lift);
}
function stopFlight() {
  if (flying) {
    clearInterval(flying.timer);
    writeFloat(flying.obj, flying.off, 0);
    flying = null;
  }
  lift = 0;
  restoreByPrefix('flight|');
}
function moveFlight(obj, vel, gravityObj, gravity, allow) {
  if (!cfg.flight || !allow || !obj || vel < 0 || gravity < 0 || !looksLikeObj(gravityObj)) {
    stopFlight();
    return;
  }
  var key = obj.toString() + ':' + gravityObj.toString();
  if (flying && flying.key !== key) stopFlight();
  overrideFloat('flight', gravityObj, gravity, 0, true);
  if (!flying) {
    lastLift = Date.now();
    flying = { key: key, obj: obj, off: vel + 4, timer: setInterval(flyStep, 16) };
    flyStep();
  }
}
function updateCamera() {
  var c = schema.cam;
  if (!schema.CAM || schema.CAM.isNull() || c.instance < 0) return;
  if (!camStaticPtr) camStaticPtr = A.vtableStatic(A.classVtable(domain, schema.CAM));
  if (!camStaticPtr || camStaticPtr.isNull()) return;
  var cam = camStaticPtr.add(c.instance).readPointer();
  if (!looksLikeObj(cam)) { restoreByPrefix('fov|'); return; }
  scaleField('fov', cam, c.sensitivity, cfg.sensitivity);
  scaleField('fov', cam, c.follow, cfg.follow_dist);
  scaleField('fov', cam, c.freeSpeed, cfg.free_speed);
  overrideFloat('fov', cam, c.rat, cfg.rat_fov, cfg.rat_fov >= 55);
  overrideFloat('fov', cam, c.sprint, Math.min(120, cfg.rat_fov + 10), cfg.rat_fov >= 55);
  overrideFloat('fov', cam, c.chef, cfg.chef_fov, cfg.chef_fov >= 55);
  overrideFloat('fov', cam, c.third, cfg.third_fov, cfg.third_fov >= 30);
  overrideFloat('fov', cam, c.free, cfg.free_fov, cfg.free_fov >= 30);
}

var lastLocalKey = '';
var godTrack = { ptr: null, engaged: false };
var lastTestModeApplied = false, originalTest = 0;
var cageApplied = false;
var cageOrig = NaN;

function clearFreeCam() {
  try {
    var C = schema.cam;
    if (C.instance < 0 || C.inFreeMode < 0) return;
    if (camStaticPtr === null) camStaticPtr = A.vtableStatic(A.classVtable(domain, schema.CAM));
    if (!camStaticPtr || camStaticPtr.isNull()) return;
    var cam = camStaticPtr.add(C.instance).readPointer();
    if (looksLikeObj(cam)) cam.add(C.inFreeMode).writeU8(0);
  } catch (e) {}
}

function applyAll(info) {
  var gm = info.gm;
  if (!gm) {
    stopFlight(); restoreAllSnaps();
    if (lastLocalKey !== '') { lastLocalKey = ''; godTrack = { ptr: null, engaged: false }; }
    return;
  }
  var G = schema.gm, R = schema.rat, M = schema.move, C = schema.chef, PC = schema.pc;

  // restore when the controlled controller changes (role switch / death / leave game)
  if (info.localKey !== lastLocalKey) {
    stopFlight();
    restoreAllSnaps();
    godTrack = { ptr: null, engaged: false };
    lastLocalKey = info.localKey;
  }

  updateCamera();
  if (!info.local || (info.role !== 'RatController' && info.role !== 'ChefController')) stopFlight();
  /* ---------------- Rat cheats ---------------- */
  if (info.role === 'RatController' && info.local) {
    var rat = info.local;

    // 无限饱食 (server-authoritative: host only)
    if (cfg.rat_hunger && info.isServer) {
      var hungerNV = nvAt(rat, R.hunger);
      if (hungerNV) nvWriteFloat(hungerNV, 1.0);
    }

    // 无限冲刺 (Owner-writable NetworkVariable: works as host and guest)
    if (cfg.rat_sprint) {
      var sprintNV = nvAt(rat, R.sprint);
      if (sprintNV) nvWriteFloat(sprintNV, 1.0);
    }

    // 无敌锁血 (Health is local owner field; RatStateVar is Owner-writable)
    if (cfg.rat_god) {
      var stateNV = nvAt(rat, R.state);
      var st = stateNV ? nvReadS32(stateNV) : 0;
      if (godTrack.ptr !== info.localKey) godTrack = { ptr: info.localKey, engaged: st !== 2 };
      writeFloat(rat, R.health, 1.0);
      writeU8(rat, R.isPoisoned, 0);
      writeFloat(rat, R.poisonTimer, 0.0);
      writeFloat(rat, R.stunTimer, 0.0);
      if (stateNV) {
        if (st === 1) { nvWriteS32(stateNV, 0); godTrack.engaged = true; }         // Stunned -> Normal
        else if (st === 2 && godTrack.engaged) { nvWriteS32(stateNV, 0); }         // Dead -> Normal (only if died while god active)
        else if (st === 0) { godTrack.engaged = true; }
      }
    } else {
      godTrack = { ptr: null, engaged: false };
    }

    // 移速倍率 (local owner simulation; shared RatMovementSettings asset)
    var mov = nvAt(rat, R.movement);
    if (mov && !mov.isNull() && looksLikeObj(mov)) {
      scaleField('rat-speed', mov, M.maxSpeed, cfg.rat_speed);
      scaleField('rat-speed', mov, M.airAccel, cfg.rat_speed*cfg.air_control);
      overrideFloat('carry',mov,M.carry,1,cfg.carry);
      scaleField('rat-jump', mov, M.jump, cfg.rat_jump);
      overrideFloat('steady', mov, M.bob, 0, cfg.steady);
      overrideFloat('steady', mov, M.landBob, 0, cfg.steady);
      overrideFloat('steady', mov, M.jumpBob, 0, cfg.steady);
      scaleField('rat-speed', mov, M.acceleration, cfg.rat_speed);
      scaleField('rat-speed', mov, M.sprintAcceleration, cfg.rat_speed);
    }

    // 交互距离倍率 (local raycast only)
    if (jobKind!==2) scaleField('rat-interact', rat, R.interact, cfg.rat_interact);

    moveFlight(rat, R.velocity, mov, M.gravity, info.ratState === 0);
    if (flying && Math.abs(lift) > 0) writeU8(rat, R.wasDropped, 1);
  }

  /* ---------------- Chef cheats ---------------- */
  if (info.role === 'ChefController' && info.local) {
    var chef = info.local;
    scaleField('chef-speed', chef, C.acceleration, cfg.chef_speed);
    scaleField('chef-speed', chef, C.crouchAcceleration, cfg.chef_speed);
    scaleField('chef-grab', chef, C.maxGrab, cfg.chef_grab);
    moveFlight(chef, C.velocity, chef, C.gravity, true);
  }

  /* ---------------- Test mode / free camera ---------------- */
  var testNV = nvAt(gm, G.test);
  if (testNV) {
    if (cfg.test_mode) {
      if (!lastTestModeApplied) { var ptrTest = nvValuePtr(testNV); if (ptrTest) originalTest = ptrTest.readU8(); }
      nvWriteU8(testNV, 1);
      lastTestModeApplied = true;
    } else if (lastTestModeApplied) {
      nvWriteU8(testNV, originalTest);
      lastTestModeApplied = false;
      if (!originalTest) clearFreeCam();
    }
  }

  /* ---------------- Cage instant open (host only) ---------------- */
  var cageNV = nvAt(gm, G.cage);
  if (cageNV) {
    if (cfg.cage_instant && info.isServer) {
      if (!cageApplied) { cageOrig = nvReadFloat(cageNV); cageApplied = true; }
      nvWriteFloat(cageNV, 0.05);
    } else if (cageApplied) {
      if (isFinite(cageOrig)) nvWriteFloat(cageNV, cageOrig);
      cageApplied = false;
      cageOrig = NaN;
    }
  }
}

/* ------------------------------------------------------------------ */
/* Status emit                                                         */
/* ------------------------------------------------------------------ */
var tickCount = 0, lastTickError = '', lastStatusAt = 0, lastNotReady = 0;

function buildStatus(info) {
  var s = {
    type: 'status', ready: true, tick: tickCount, flying: !!flying,
    privateRoom: !!info.gm && nvReadS32(nvAt(info.gm, schema.gm.visibility))===1,
    mode: info.gm ? nvReadS32(nvAt(info.gm, schema.gm.mode)) : -1,
    state: info.state, stateName: info.stateName,
    isServer: info.isServer, isHost: info.isHost,
    role: info.role, roleName: info.roleName,
    players: info.counts.players, rats: info.counts.rats, chefs: info.counts.chefs
  };
  if (info.hp !== null && !isNaN(info.hp)) s.hp = Math.round(info.hp * 100);
  if (info.hunger !== null) s.hunger = Math.round(info.hunger * 100);
  if (info.sprint !== null) s.sprint = Math.round(info.sprint * 100);
  if (info.ratState !== null) s.ratState = info.ratState;
  if (info.state===3 && (s.privateRoom || s.isServer)) {
    if (taskInfo) s.tasks = taskInfo;
    if (scoutInfo) s.scout = scoutInfo;
    if (savedPoints) s.points = savedPoints;
    if (jobKind) s.exploreJob = jobKind;
  }
  return s;
}

function tick(force) {
  tickCount++;
  var now = Date.now();

  // watchdog: if Python stops heart-beating, restore everything
  if (now - lastCfgAt > 4000 && cfgActive(cfg)) {
    cfg = defaultCfg();
    lastCfgAt = now;
    log('心跳超时，已自动关闭全部功能');
  }

  if (!initialized) {
    try {
      init();
      lastInitErrorNotify = '';
    } catch (e) {
      var msg = String(e && e.message ? e.message : e);
      if (msg !== lastInitErrorNotify || now - lastNotReady > 1500) {
        lastInitErrorNotify = msg;
        lastNotReady = now;
        send({ type: 'status', ready: false, error: msg, tick: tickCount });
      }
      return;
    }
  }

  try {
    var gm = gmInstance();
    var info = readInfo(gm);
    applyAll(info);
    var status = buildStatus(info);
    status.type = 'status';
    status.ready = true;
    if (now - lastStatusAt >= 250 || force) {
      lastStatusAt = now;
      send(status);
    }
    lastTickError = '';
  } catch (e) {
    var em = String(e && e.stack ? e.stack : e);
    stopFlight();
    if (em !== lastTickError) {
      lastTickError = em;
      log('循环异常: ' + em);
    }
  }
}
var lastInitErrorNotify = '';

/* ------------------------------------------------------------------ */
/* RPC API (called from Python)                                        */
/* ------------------------------------------------------------------ */
function endGameByResult(result) {
  if (!initialized) {
    try { init(); } catch (e) { return { ok: false, err: String(e && e.message ? e.message : e) }; }
  }
  var gm = gmInstance();
  if (!gm) return { ok: false, err: '未找到 GameManager（请先进入游戏）' };
  var info = readInfo(gm);
  if (!info.isServer) return { ok: false, err: '仅房主可用（当前是客人）' };
  if (info.state !== 3) return { ok: false, err: '当前不在对局中（状态: ' + info.stateName + '）' };
  var m = A.classGetMethod(schema.GM, cs('EndGame'), 1);
  if (!m || m.isNull()) return { ok: false, err: '找不到 GameManager.EndGame 方法' };
  var val = Memory.alloc(16);
  val.writeS32(result | 0);
  var args = Memory.alloc(16);
  args.writePointer(val);
  var exc = Memory.alloc(8);
  exc.writePointer(NULL);
  A.runtimeInvoke(m, gm, args, exc);
  if (!exc.readPointer().isNull()) return { ok: false, err: 'EndGame 抛出托管异常' };
  return { ok: true };
}

/* 一键复活：
 *  - 当前是老鼠标 (RatController) 且处于 Stunned/Dead：本地把状态拉回 Normal 并清伤害/中毒/眩晕，
 *    RatStateVar 是 Owner 写权限，服务端会接受（房主/客人都有效）。
 *  - 当前是幽灵 (GhostController)：按游戏自带的“五芒星复活”流程，构造 NetworkBehaviourReference
 *    并调用 GameManager.ReviveGhostRatServerRpc（ServerRpc，房主处理：在幽灵位置生成新老鼠、
 *    继承控制客户端、销毁幽灵；客人客户端也可直接调用）。
 */
function reviveLocal() {
  if (!initialized) {
    try { init(); } catch (e) { return { ok: false, err: String(e && e.message ? e.message : e) }; }
  }
  var gm = gmInstance();
  if (!gm) return { ok: false, err: '未找到 GameManager（请先进入大厅或对局）' };
  var info = readInfo(gm);
  var local = info.local;
  if (!local) return { ok: false, err: '未找到当前操控角色' };

  if (info.role === 'RatController') {
    var R = schema.rat;
    var stateNV = nvAt(local, R.state);
    var st = stateNV ? nvReadS32(stateNV) : 0;
    if (st === 0) return { ok: false, err: '当前没有死亡/眩晕，无需复活' };
    writeFloat(local, R.health, 1.0);
    writeU8(local, R.isPoisoned, 0);
    writeFloat(local, R.poisonTimer, 0.0);
    writeFloat(local, R.stunTimer, 0.0);
    if (stateNV) nvWriteS32(stateNV, 0);
    return { ok: true, msg: (st === 2 ? '已原地复活（死亡→正常）' : '已解除眩晕') };
  }

  if (info.role === 'GhostController') {
    var P = schema.pc;
    if (P.netObjId < 0 || P.netBehId < 0) return { ok: false, err: '缺少 NetworkBehaviour Id 字段' };
    var objId, behId;
    try {
      objId = local.add(P.netObjId).readU64();
      behId = local.add(P.netBehId).readU16();
    } catch (e) { return { ok: false, err: '读取 NetworkObjectId 失败' }; }
    if (objId.toString() === '0') return { ok: false, err: '幽灵尚未完成网络生成（NetworkObjectId=0）' };
    var m = A.classGetMethod(schema.GM, cs('ReviveGhostRatServerRpc'), 1);
    if (!m || m.isNull()) return { ok: false, err: '找不到 GameManager.ReviveGhostRatServerRpc 方法' };
    // NetworkBehaviourReference: [0..7] = NetworkObjectReference.m_NetworkObjectId (ulong),
    //                            [8..9] = m_NetworkBehaviourId (ushort), 其余补 0
    var ref = Memory.alloc(32);
    for (var i = 0; i < 32; i++) ref.add(i).writeU8(0);
    ref.writeU64(objId);
    ref.add(8).writeU16(behId);
    var args = Memory.alloc(16);
    args.writePointer(ref);
    var exc = ensureExc();
    A.runtimeInvoke(m, gm, args, exc);
    if (!exc.readPointer().isNull()) return { ok: false, err: 'ReviveGhostRatServerRpc 抛出托管异常' };
    return { ok: true, msg: '已发送复活请求（幽灵→新老鼠，等待服务器生成）' };
  }
  return { ok: false, err: '当前角色（' + (info.roleName || info.role) + '）无法复活' };
}

/* 一键完成任务：把餐厅剩余评分 RestaurantRatingVar 清零，
 * 服务端 CheckWinConditions 下一帧就会走原生结算逻辑 EndGame(RatsCompletedGoals)。
 * Party 模式下该分支被跳过，因此补一次 EndGame 调用。仅房主可用。 */
function completeGoalsAction() {
  if (!initialized) {
    try { init(); } catch (e) { return { ok: false, err: String(e && e.message ? e.message : e) }; }
  }
  var gm = gmInstance();
  if (!gm) return { ok: false, err: '未找到 GameManager（请先进入游戏）' };
  var info = readInfo(gm);
  if (!info.isServer) return { ok: false, err: '仅房主可用（当前是客人）' };
  if (info.state !== 3) return { ok: false, err: '当前不在对局中（状态: ' + info.stateName + '）' };
  var G = schema.gm;
  var ratingNV = nvAt(gm, G.rating);
  if (!ratingNV) return { ok: false, err: '找不到 RestaurantRatingVar' };

  var modeNV = nvAt(gm, G.mode);
  var mode = modeNV ? nvReadS32(modeNV) : 0;
  if (mode === 2) {
    return endGameByResult(8);
  }
  nvWriteS32(ratingNV, 0);
  return { ok: true, msg: '已清零剩余任务评分，触发原生任务完成结算' };
}

// End-game UI and respawn require Unity's game thread. Listen for just one Update.
var pendingAction = null;
function nextUpdate(fn) {
  if (!initialized || !gmInstance()) return { ok: false, err: '请先进入游戏' };
  if (pendingAction) return { ok: false, err: '上一次操作仍在等待游戏响应' };
  var update = A.classGetMethod(schema.GM, cs('Update'), 0);
  if (update.isNull()) return { ok: false, err: '无法定位游戏更新方法' };
  var compile = new NativeFunction(MOD.getExportByName('mono_compile_method'), 'pointer', ['pointer']);
  var address = compile(update);
  if (address.isNull()) return { ok: false, err: '无法定位游戏主线程' };
  return new Promise(function(resolve) {
    var timer, listener, done = false;
    function finish(res) {
      if (done) return;
      done = true;
      pendingAction = null;
      if (timer) clearTimeout(timer);
      if (listener) listener.detach();
      resolve(res);
    }
    listener = Interceptor.attach(address, { onEnter: function() {
      if (done) return;
      try { finish(fn()); } catch (e) { finish({ok:false, err:String(e)}); }
    } });
    pendingAction = finish;
    timer = setTimeout(function() { finish({ok:false, err:'游戏未响应，请回到对局重试'}); }, 1600);
  });
}

// Optional single-player / private room tools. Loaded only on first use.
var explorePath = "__RAT_EXPLORE_PATH__";
var activityMask = 0x380ff, scoutInfo = null;
var exploreMethods = null, markerBits = 0, jobKind = 0, badgeUntil = 0, taskInfo = null, savedPoints = 0;
function unpackTasks(bits) {
  var first = bits & 31, second = (bits >>> 5) & 31, clue = bits >>> 10;
  var ids = [first,second].filter(function(n){return n>0 && n<=19;}).map(function(n){return n-1;});
  return {ids:ids, code:ids.indexOf(2)>=0 && clue>0 && clue<=10000 ? ('0000'+(clue-1)).slice(-4) : ''};
}
function loadExplore() {
  if (exploreMethods) return;
  var assembly = A.domainAssemblyOpen(domain, cs(explorePath));
  if (!assembly || assembly.isNull()) throw new Error('缺少探索组件，请检查 RatExplore25.dll');
  var img = A.assemblyGetImage(assembly);
  if (!img || img.isNull()) throw new Error('无法读取探索组件');
  var cls = A.classFromName(img, cs('RatTrainer'), cs('Explore'));
  if (!cls || cls.isNull()) throw new Error('组件与当前游戏不兼容');
  var run = A.classGetMethod(cls, cs('Run'), 1);
  var pulse = A.classGetMethod(cls, cs('Pulse'), 1);
  if (run.isNull() || pulse.isNull()) throw new Error('探索组件版本不匹配');
  var report = A.classGetMethod(cls, cs('Report'), 0);
  exploreMethods = {Run:run, Pulse:pulse, Report:report,
    chars:new NativeFunction(MOD.getExportByName('mono_string_chars'),'pointer',['pointer']),
    length:new NativeFunction(MOD.getExportByName('mono_string_length'),'int',['pointer'])};
}
function invokeExplore(method, value) {
  var arg = Memory.alloc(4), argv = Memory.alloc(Process.pointerSize), exc = Memory.alloc(Process.pointerSize);
  arg.writeS32(value);
  argv.writePointer(arg);
  exc.writePointer(NULL);
  var boxed = A.runtimeInvoke(exploreMethods[method], NULL, argv, exc);
  if (!exc.readPointer().isNull() || !boxed || boxed.isNull()) throw new Error('探索组件执行异常，请检查游戏版本');
  return A.objectUnbox(boxed).readS32();
}
function readReport() {
  var methods=exploreMethods;
  if (!methods || !methods.Report || methods.Report.isNull()) return null;
  var exc=Memory.alloc(Process.pointerSize);
  exc.writePointer(NULL);
  var str=A.runtimeInvoke(methods.Report,NULL,NULL,exc);
  if (str.isNull() || !exc.readPointer().isNull()) return null;
  var n=methods.length(str);
  if (n<=2 || n>4096) return null;
  return JSON.parse(methods.chars(str).readUtf16String(n));
}
function exploreFlags(raw) {
  var radius = Math.round(num(raw.explore_range, 5, 100, 30));
  var overlays=(raw.radar?128:0) | (raw.traps?32768:0) | (raw.alert?65536:0) | (raw.reticle?131072:0);
  if (raw.alert) overlays |= Math.round(num(raw.alert_range,2,25,8))<<18;
  return overlays | (radius << 8) | (raw.show_players ? 1 : 0) | (raw.show_food ? 2 : 0) | (raw.show_goals ? 4 : 0) | (raw.team_share ? 8 : 0) | (raw.supply_share ? 64 : 0);
}
function workshopCommand(cmd) {
  return Number.isInteger(cmd) && ((cmd>=30 && cmd<=44) || (cmd>=60 && cmd<=79));
}
function exploreResult(code, cmd) {
  if ((cmd===42 || cmd===43) && code>=0) return {ok:true,msg:'已为 '+code+' 份食物'+(cmd%2?'消毒':'下毒')};
  if (code===207) return {ok:true,msg:'已发起下毒，请保持瞄准至交互结束'};
  if (code===200) {
    var rows=[];
    for (var i=0; i<9; i++) rows.push(String(invokeExplore('Run',10+i)));
    if (!rows.every(function(r){return /^[1-9]{9}$/.test(r);})) return {ok:false,err:'题面已变化，请重试'};
    return {ok:true,grid:rows,msg:'本机答案已显示，再按快捷键收起'};
  }
  if (code===201) return {ok:true,msg:'已发起普通拾取，等待游戏同步'};
  if (code===203) return {ok:true,job:cmd,msg:cmd===1 ? '逐格填写中，再按一次可停止' : '正在瞄准食物，等待游戏确认'};
  if (code===204) return {ok:true,msg:'游戏已确认数独完成'};
  if (code===205) return {ok:true,msg:'游戏已确认拿到食物'};
  if (code===206) return {ok:true,msg:'已停止，已同步的操作会保留'};
  var errors = ['','仅限单人或私人对局中使用','需要操控清醒的老鼠',
    '未找到未完成的 9×9 数独','题面无效或求解超时，棋盘未修改','数独已经填好',
    '游戏未通过数独校验','请先放下手里的物品','被抓住或躲藏时无法吸取',
    '范围内没有可拾取的无毒食物','无法启动透视标记','游戏未确认拾取，请检查手持物品',
    '对局已变化，探索助手已关闭','协作未就绪，请确认双方均已开启并重试',
    '请用第一人称对准范围内无遮挡的无毒食物','房主未回复，请确认双方版本与协作开关',
    '对局或操作状态改变，已停止','数字同步超时或被改动，已暂停填写','请靠近棋盘并面向可填格，再次启动',
    '请先恢复角色控制，离开藏身处或放下老鼠','当前没有中毒','仅房主可以批量处理食物',
    '请手持有剩余次数的毒药瓶，瞄准可下毒的食物','请双方开启物品协作','该物品在当前版本中不可生成',
    '面前空间不足，请换个位置','游戏未确认生成，已停止','半径内没有符合条件的空闲食物',
    '当前角色没有位置同步权限','本局还没有记录这个位置','请对准范围内的地面',
    '没有找到可用目标','目标附近没有可站立的位置','游戏未确认传送','请先停止当前操作','操作太快，请稍后再试'];
  if (code < 0) return {ok:false, err:errors[-code] || '操作未完成'};
  if (workshopCommand(cmd)) {
    if (cmd>=60 && cmd<=69) return {ok:true,msg:'已在面前生成物品'};
    if (cmd===40 || cmd===41) return {ok:true,msg:'已为 '+code+' 份食物'+(cmd%2?'消毒':'下毒')};
    var messages={30:'已记录当前位置',31:'已到达标记点',32:'已返回上一位置',38:'已解除自身中毒',44:'已解毒并恢复生命和体力'};
    return {ok:true,msg:messages[cmd] || '已传送到目标附近'};
  }
  if (cmd===1) return {ok:true,msg:'数独校验通过，已填入 '+code+' 格'};
  return {ok:true,msg:cmd===2 ? '已将最近的无毒食物吸到手中' : '标记已启用'};
}
function stopMarkers() {
  if (markerBits && exploreMethods) {
    try { invokeExplore('Pulse', 0); } catch (_) {}
  }
  markerBits = jobKind = badgeUntil = 0;
  taskInfo = scoutInfo = null;
  savedPoints = 0;
}
function exploreAction(cmd, raw) {
  var flags = exploreFlags(raw) | (markerBits & 32);
  return nextUpdate(function() {
    var gm = gmInstance();
    if (!gm || nvReadS32(nvAt(gm,schema.gm.state))!==3)
      return exploreResult(-1,cmd);
    loadExplore();
    if (jobKind && cmd && cmd !== jobKind) return {ok:false,err:'请先停止当前操作'};
    if (jobKind || Date.now()<badgeUntil) flags |= 16;
    invokeExplore('Pulse',flags);
    var code = invokeExplore('Run',cmd);
    if (cmd===42 || cmd===43) return exploreResult(code,cmd);
    if (code===202) return waitForHost(cmd);
    if (workshopCommand(cmd) && code===0 && ((cmd>=30 && cmd<=37) || cmd===39 || cmd>=70)) {
      savedPoints = invokeExplore('Pulse',-4);
      markerBits = (flags & activityMask) | 32;
    }
    if (code===203) { jobKind = cmd; markerBits = (flags & activityMask) | 16; }
    if (code===206) { jobKind = 0; badgeUntil = Date.now()+1800; }
    if (jobKind && code!==203 && cmd!==0) jobKind = 0;
    var result = exploreResult(code, cmd);
    if (cmd===0 && result.ok) markerBits = flags & activityMask;
    return result;
  });
}
function waitForHost(cmd) {
  var deadline = Date.now()+1900;
  return new Promise(function(resolve) {
    function check() {
      try {
        var code=invokeExplore('Pulse',-1);
        if (code!==202) return resolve(exploreResult(code,cmd));
        if (Date.now()>=deadline) return resolve(exploreResult(-15,cmd));
        setTimeout(check,60);
      } catch (_) { resolve(exploreResult(-10,cmd)); }
    }
    check();
  });
}
function syncMarkers(raw) {
  var flags = exploreFlags(raw) | (markerBits & 32);
  if (jobKind) {
    var state = invokeExplore('Pulse',-2);
    if (state < 300) {
      var result = exploreResult(state || -16,jobKind);
      jobKind = 0;
      badgeUntil = Date.now()+1800;
      send({type:'exploreDone',msg:result.msg || result.err});
    }
  }
  if (jobKind || Date.now()<badgeUntil) flags |= 16;
  if (!(flags & activityMask)) {
    stopMarkers();
    return {ok:true};
  }
  if (!markerBits) return exploreAction(0,raw);
  var status = invokeExplore('Pulse',flags);
  if (status < 0) {
    stopMarkers();
    // A Unity scene change can discard the local overlay. Recheck the current
    // room on Update and restore only visuals, never co-op or game actions.
    if (status===-12 && !(flags & (8|16|32|64))) return exploreAction(0,raw);
    if ((flags & activityMask)===32 && status===-12) return {ok:true};
    return exploreResult(status,0);
  }
  markerBits = flags & activityMask;
  if (flags & 32) {
    savedPoints = invokeExplore('Pulse',-4);
    if (!savedPoints) markerBits &= ~32;
  }
  var packet = null;
  if (flags & (4|128|32768|65536)) {
    try { packet=readReport(); } catch (_) { packet=null; }
  }
  scoutInfo = packet && (flags & (128|65536)) ? {dots:(flags&128)?packet.dots:[],alert:(flags&65536)?packet.alert:''} : null;
  taskInfo = (flags & 4) ? unpackTasks(packet ? packet.tasks : invokeExplore('Pulse',-3)) : null;
  if (taskInfo && packet) taskInfo.hints=packet.hints;
  return {ok:true};
}

rpc.exports = {
  ping: function () { return 'pong'; },
  explore: function(cmd,raw) {
    if (cmd !== 1 && cmd !== 2 && !workshopCommand(cmd)) return {ok:false, err:'未知操作'};
    return exploreAction(cmd,raw);
  },
  setConfig: function (raw) {
    if (!initialized) { try { init(); } catch (e) { return { ok: false, err: String(e && e.message ? e.message : e) }; } }
    cfg = sanitizeCfg(raw);
    lastCfgAt = Date.now();
    firstCfgSeen = true;
    try { return syncMarkers(raw || {}); }
    catch(e) { stopMarkers(); return {ok:false, err:String(e)}; }
  },
  resetAll: function () {
    stopMarkers();
    if (pendingAction) pendingAction({ok:false, err:"已取消"});
    cfg = defaultCfg();
    lastCfgAt = Date.now();
    stopFlight();
    restoreAllSnaps();
    lastLocalKey = '';
    godTrack = { ptr: null, engaged: false };
    try {
      var gm = gmInstance();
      var G = schema.gm;
      if (gm) {
        var testNV = nvAt(gm, G.test);
        if (testNV && lastTestModeApplied) { nvWriteU8(testNV, originalTest); if (!originalTest) clearFreeCam(); }
        var cageNV = nvAt(gm, G.cage);
        if (cageNV && cageApplied && isFinite(cageOrig)) nvWriteFloat(cageNV, cageOrig);
      }
    } catch (e) {}
    lastTestModeApplied = false;
    cageApplied = false;
    cageOrig = NaN;
    return { ok: true };
  },
  endGame: function (result) { return nextUpdate(function() { return endGameByResult(result); }); },
  revive: function () { return nextUpdate(reviveLocal); },
  completeGoals: function () { return nextUpdate(completeGoalsAction); },
  toggleCamera: function () {
    if (!initialized || !cfg.test_mode) return {ok:false, err:'请先开启测试模式'};
    var c = schema.cam;
    if (c.instance < 0 || c.inFreeMode < 0 || !camStaticPtr || camStaticPtr.isNull())
      return {ok:false, err:'当前没有可切换的镜头'};
    var cam = camStaticPtr.add(c.instance).readPointer();
    if (!looksLikeObj(cam)) return {ok:false, err:'镜头未就绪'};
    var active = !readBool(cam, c.inFreeMode);
    writeU8(cam, c.inFreeMode, active ? 1 : 0);
    return {ok:true, msg:active ? '已切换到自由镜头' : '已返回角色镜头'};
  },
  getInfo: function () {
    try {
      if (!initialized) init();
      var gm = gmInstance();
      var info = readInfo(gm);
      return { ready: true, schema: { gm: schema.gm, rat: schema.rat, chef: schema.chef }, status: buildStatus(info) };
    } catch (e) { return { ready: false, err: String(e && e.message ? e.message : e) }; }
  }
};

/* ------------------------------------------------------------------ */
setInterval(function () { tick(false); }, 60);
log('agent loaded, waiting for config');
