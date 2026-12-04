"""Robot Plasterer 3D — Калинковичи (Panda3D).

Робот-штукатур на гусеничной платформе обходит районы Калиноквичей и
отштукатуривает фасады зданий. Смесь тратится при работе — заправляйся на
станции (жёлтый цилиндр).

Управление:
  W/S       — ехать вперёд/назад
  A/D       — повернуть влево/вправо
  Мышь      — оглядеться
  Пробел    — штукатурить фасад (зажать, глядя на здание)
  R         — заправиться на станции
  ESC       — выход / меню
"""

import json
import math
import os
import sys
import random

from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectFrame, DirectButton
from panda3d.core import (
    Vec3, Vec4, TextNode, NodePath, CollisionTraverser, CollisionNode,
    CollisionSphere, CollisionRay, CollisionHandlerQueue, CollisionHandlerPusher,
    BitMask32, AntialiasAttrib, TransparencyAttrib, PointLight, AmbientLight,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SCREEN_W = 1280
SCREEN_H = 720

ROBOT_SPEED = 7.0
ROBOT_ROT_SPEED = 110.0
PLASTER_RANGE = 7.0
PLASTER_RATE = 14.0
MIX_DRAIN_RATE = 12.0
MIX_MAX = 100.0
BUILDING_PROGRESS_MAX = 100.0

SAVE_PATH = os.path.join(os.path.expanduser("~"), ".robot_plasterer_3d_save.json")

# Districts: (name, [buildings...]) where building = (name, x, y, sx, sy, sz)
DISTRICTS = [
    ("Центр", [
        ("Ж/д вокзал",        -22,  18, 3.2, 5.0, 4.2),
        ("Администрация",      10,  14, 4.0, 3.6, 4.6),
        ("Центральный рынок", -14, -12, 3.6, 4.2, 3.8),
        ("Школа №1",          20,  -6, 3.4, 5.2, 4.0),
    ]),
    ("Запад", [
        ("Дом культуры",      -6, -22, 4.2, 4.0, 4.2),
        ("Почта",              4,  24, 2.6, 3.0, 3.4),
        ("Аптека",           -26,  -6, 2.4, 2.8, 3.2),
        ("Автостанция",       24,  16, 3.8, 4.4, 3.6),
    ]),
    ("Север", [
        ("Библиотека",       -18,  30, 3.0, 4.0, 3.8),
        ("Больница",          8,  34, 4.4, 4.8, 4.4),
        ("Магазин",         -28,  12, 2.8, 3.2, 3.4),
        ("Сельхозтехника",   14,  28, 3.6, 4.0, 3.6),
    ]),
]


class RobotPlasterer3D(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        props = self.win.getProperties()
        props.setSize(SCREEN_W, SCREEN_H)
        self.win.requestProperties(props)
        self.setBackgroundColor(0.55, 0.75, 0.92)
        self.camLens.setFov(70)
        self.camLens.setNearFar(0.5, 300.0)
        render.setAntialias(AntialiasAttrib.MAuto)

        # Lighting
        alight = AmbientLight("alight")
        alight.setColor(Vec4(0.5, 0.5, 0.55, 1))
        render.setLight(render.attachNewNode(alight))
        plight = PointLight("plight")
        plight.setColor(Vec4(1, 1, 0.9, 1))
        plnp = render.attachNewNode(plight)
        plnp.setPos(0, 0, 40)
        render.setLight(plnp)

        # Input
        self.keyMap = {
            "forward": False, "back": False,
            "left": False, "right": False, "plaster": False,
        }
        for k, v in [("w", "forward"), ("s", "back"),
                     ("a", "left"), ("d", "right")]:
            self.accept(k, self._set_key, [v, True])
            self.accept(k + "-up", self._set_key, [v, False])
        self.accept("space", self._set_key, ["plaster", True])
        self.accept("space-up", self._set_key, ["plaster", False])
        self.accept("r", self.refill)
        self.accept("escape", self.toggle_menu)

        # State
        self.robot_h = 0.0
        self.robot_pos = Vec3(0, 0, 0)
        self.mix = MIX_MAX
        self.plastered_count = 0
        self.total_buildings = 0
        self.district_index = 0
        self.level_complete = False
        self.particles = []
        self.msg = ""
        self.msg_timer = 0

        # Collision
        self.cTrav = CollisionTraverser("cTrav")
        self.cHandler = CollisionHandlerPusher()
        self.cHandler.addInPattern("into")

        # Build world
        self._build_terrain()
        self._build_city()
        self._build_robot()
        self._build_mixer_station()
        self._setup_collisions()
        self._build_hud()

        # Camera
        self.camera_dist = 12.0
        self.camera_h = 8.0

        # Menu
        self.menu_frame = None
        self.menu_open = False

        # Tasks
        self.taskMgr.add(self.update, "update")
        self.taskMgr.add(self.camera_task, "camera")
        self.taskMgr.add(self.particle_task, "particles")

        # Load save
        self.load_save()

    # ------------------------------------------------------------------ #
    # Input / menu
    # ------------------------------------------------------------------ #
    def _set_key(self, key, value):
        if not self.menu_open:
            self.keyMap[key] = value

    def toggle_menu(self):
        self.menu_open = not self.menu_open
        if self.menu_open:
            self._show_menu()
        else:
            self._hide_menu()

    def _show_menu(self):
        self._hide_menu()
        f = DirectFrame(frameColor=(0, 0, 0, 0.6), frameSize=(-1.6, 1.6, -1.2, 1.2))
        f.reparentTo(self.aspect2d)
        self.menu_frame = f

        OnscreenText(parent=f, text="РОБОТ-ШТУКАТУР", pos=(0, 0.6), scale=0.12,
                     fg=(1, 1, 1, 1), align=TextNode.ACenter, mayChange=False)

        def start():
            self._hide_menu()
        def quit_game():
            sys.exit()

        DirectButton(parent=f, text="Продолжить", pos=(0, 0.1), scale=0.08,
                     command=start, frameColor=(0.2, 0.5, 0.8, 1))
        DirectButton(parent=f, text="Сброс прогресса", pos=(0, -0.15), scale=0.07,
                     command=self.reset_save, frameColor=(0.7, 0.2, 0.2, 1))
        DirectButton(parent=f, text="Выход", pos=(0, -0.45), scale=0.08,
                     command=quit_game, frameColor=(0.3, 0.3, 0.3, 1))

        self.accept("escape", self.toggle_menu)

    def _hide_menu(self):
        if self.menu_frame:
            self.menu_frame.destroy()
            self.menu_frame = None
        self.accept("escape", self.toggle_menu)

    # ------------------------------------------------------------------ #
    # World
    # ------------------------------------------------------------------ #
    def _build_terrain(self):
        ground = loader.loadModel("plane")
        ground.reparentTo(render)
        ground.setScale(70, 70, 1)
        ground.setPos(0, 0, 0)
        ground.setColor(0.28, 0.32, 0.28, 1)
        ground.setTwoSided(True)

        for i in range(-35, 36, 5):
            line = loader.loadModel("cube")
            line.reparentTo(render)
            line.setScale(0.1, 0.1, 0.05)
            line.setPos(i, 0, 0.03)
            line.setColor(0.42, 0.46, 0.42, 1)
            line2 = loader.loadModel("cube")
            line2.reparentTo(render)
            line2.setScale(0.1, 0.1, 0.05)
            line2.setPos(0, i, 0.03)
            line2.setColor(0.42, 0.46, 0.42, 1)

    def _box(self, parent, x, y, z, sx, sy, sz, color):
        m = loader.loadModel("box")
        m.reparentTo(parent)
        m.setPos(x, y, z)
        m.setScale(sx, sy, sz)
        m.setColor(*color)
        return m

    def _build_city(self):
        self.buildings = []
        grey = Vec4(0.52, 0.52, 0.55, 1)
        white = Vec4(0.92, 0.93, 0.95, 1)
        roof = Vec4(0.20, 0.22, 0.26, 1)

        dist_name, blds = DISTRICTS[self.district_index]
        self.total_buildings = len(blds)

        for name, x, y, sx, sy, sz in blds:
            root = NodePath(name)
            root.reparentTo(render)
            root.setPos(x, y, 0)

            coll = root.attachNewNode(CollisionNode("bld_" + name))
            coll.node().addSolid(CollisionSphere(0, 0, sz * 0.5, max(sx, sy, sz) * 0.6 + 1.0))
            coll.node().setFromCollideMask(BitMask32.bit(1))
            coll.node().setIntoCollideMask(BitMask32.allOff())
            self.cTrav.addCollider(coll, self.cHandler)

            facade = self._box(root, 0, sy / 2, sz / 2, sx, 0.12, sz, grey)
            wall_l = self._box(root, -sx / 2, 0, sz / 2, 0.12, sy, sz, grey)
            wall_r = self._box(root, sx / 2, 0, sz / 2, 0.12, sy, sz, grey)
            wall_b = self._box(root, 0, -sy / 2, sz / 2, sx, 0.12, sz, grey)
            self._box(root, 0, 0, sz + 0.06, sx * 1.1, sy * 1.1, 0.12, roof)

            tn = TextNode("label_" + name)
            tn.setText(name)
            tn.setAlign(TextNode.ACenter)
            tn.setTextColor(1, 1, 1, 1)
            tn.setCardColor(0, 0, 0, 0.5)
            tn.setCardAsMargin(0.15, 0.15, 0.15, 0.15)
            label = root.attachNewNode(tn)
            label.setPos(0, 0, sz + 1.1)
            label.setScale(0.15)
            label.setBillboardPointEye()

            marker = loader.loadModel("cylinder")
            marker.reparentTo(root)
            marker.setPos(0, sy / 2 + 0.07, sz * 0.35)
            marker.setScale(0.45, 0.45, 0.7)
            marker.setColor(0.85, 0.55, 0.15, 1)
            marker.setH(90)
            marker.setTransparency(TransparencyAttrib.MAlpha)

            self.buildings.append({
                "root": root, "name": name, "coll": coll,
                "progress": 0.0, "max": BUILDING_PROGRESS_MAX,
                "plastered": False, "facade": facade,
            })

        # District label
        OnscreenText(text=f"Район: {dist_name}", pos=(-1.35, 0.68), scale=0.06,
                     fg=(0.9, 0.9, 1, 1), align=TextNode.ALeft, mayChange=False)

    def _build_robot(self):
        self.robot = NodePath("robot")
        self.robot.reparentTo(render)
        self.robot.setPos(0, 0, 0.9)

        body = loader.loadModel("box")
        body.reparentTo(self.robot)
        body.setPos(0, 0, 0.5)
        body.setScale(1.1, 0.75, 0.5)
        body.setColor(0.28, 0.42, 0.62, 1)

        for sx in (-0.62, 0.62):
            track = loader.loadModel("box")
            track.reparentTo(self.robot)
            track.setPos(sx, 0, 0.28)
            track.setScale(0.14, 0.78, 0.52)
            track.setColor(0.15, 0.15, 0.17, 1)

        head = loader.loadModel("box")
        head.reparentTo(self.robot)
        head.setPos(0.55, 0, 0.78)
        head.setScale(0.42, 0.42, 0.42)
        head.setColor(0.85, 0.45, 0.18, 1)

        nozzle = loader.loadModel("box")
        nozzle.reparentTo(head)
        nozzle.setPos(0.42, 0, 0)
        nozzle.setScale(0.3, 0.2, 0.14)
        nozzle.setColor(0.2, 0.2, 0.22, 1)

        self.robotColl = self.robot.attachNewNode(CollisionNode("robot"))
        self.robotColl.node().addSolid(CollisionSphere(0, 0, 0.5, 0.75))
        self.robotColl.node().setFromCollideMask(BitMask32.bit(1))
        self.robotColl.node().setIntoCollideMask(BitMask32.bit(1))
        self.cTrav.addCollider(self.robotColl, self.cHandler)

    def _build_mixer_station(self):
        self.mixer = NodePath("mixer")
        self.mixer.reparentTo(render)
        self.mixer.setPos(0, 0, 0)
        cyl = loader.loadModel("cylinder")
        cyl.reparentTo(self.mixer)
        cyl.setPos(0, 0, 1.0)
        cyl.setScale(1.6, 1.6, 2.0)
        cyl.setColor(0.9, 0.75, 0.15, 1)
        top = loader.loadModel("cylinder")
        top.reparentTo(self.mixer)
        top.setPos(0, 0, 2.0)
        top.setScale(1.8, 1.8, 0.25)
        top.setColor(0.6, 0.5, 0.1, 1)

    def _setup_collisions(self):
        # Pusher keeps robot out of buildings
        self.cHandler.addCollider(self.robotColl, self.robot)

    # ------------------------------------------------------------------ #
    # HUD
    # ------------------------------------------------------------------ #
    def _build_hud(self):
        self.hud_mix = OnscreenText(text="Смесь: 100%", pos=(-1.35, 0.92),
                                    scale=0.07, fg=(0.9, 0.75, 0.15, 1),
                                    align=TextNode.ALeft, mayChange=True)
        self.hud_progress = OnscreenText(text="Фасады: 0/4", pos=(-1.35, 0.84),
                                         scale=0.07, fg=(1, 1, 1, 1),
                                         align=TextNode.ALeft, mayChange=True)
        self.hud_district = OnscreenText(text="", pos=(-1.35, 0.76), scale=0.06,
                                         fg=(0.9, 0.9, 1, 1), align=TextNode.ALeft, mayChange=True)
        self.hud_help = OnscreenText(text="W/A/S/D — ехать   Пробел — штукатурить   R — заправиться   ESC — меню",
                                     pos=(-1.35, -0.92), scale=0.055, fg=(0.9, 0.9, 1, 1),
                                     align=TextNode.ALeft, mayChange=False)
        self.hud_msg = OnscreenText(text="", pos=(0, -0.84), scale=0.07,
                                    fg=(1, 0.9, 0.5, 1), align=TextNode.ACenter, mayChange=True)
        self.msg_timer = 0

    def set_msg(self, text, frames=90):
        self.hud_msg.setText(text)
        self.msg_timer = frames

    def _refresh_hud(self):
        self.hud_mix.setText(f"Смесь: {int(self.mix)}%")
        done = sum(1 for b in self.buildings if b["plastered"])
        self.hud_progress.setText(f"Фасады: {done}/{self.total_buildings}")
        dist_name, _ = DISTRICTS[self.district_index]
        self.hud_district.setText(f"Район: {dist_name}")

    # ------------------------------------------------------------------ #
    # Save / load
    # ------------------------------------------------------------------ #
    def save_data(self):
        data = {
            "district_index": self.district_index,
            "plastered": [b["name"] for b in self.buildings if b["plastered"]],
            "mix": self.mix,
        }
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def load_save(self):
        if not os.path.exists(SAVE_PATH):
            return
        try:
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.district_index = min(data.get("district_index", 0), len(DISTRICTS) - 1)
            self._plastered_names = set(data.get("plastered", []))
            self.mix = float(data.get("mix", MIX_MAX))
        except (OSError, ValueError):
            self._plastered_names = set()

    def reset_save(self):
        self._plastered_names = set()
        self.district_index = 0
        self.mix = MIX_MAX
        self.save_data()
        self.set_msg("Прогресс сброшен", 70)

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def refill(self):
        if self.menu_open:
            return
        dist = (self.robot_pos - Vec3(0, 0, 0)).length2d()
        if dist < 7.0:
            self.mix = MIX_MAX
            self.set_msg("Смесь заправлена!", 70)
        else:
            self.set_msg("Подойди к заправочной станции", 70)

    def _spawn_particles(self, pos):
        for _ in range(6):
            p = {
                "node": loader.loadModel("box").reparentTo(render),
                "pos": Vec3(pos),
                "vel": Vec3(random.uniform(-2, 2), random.uniform(-2, 2), random.uniform(2, 5)),
                "life": 0.6,
            }
            p["node"].setScale(0.15)
            p["node"].setColor(0.95, 0.96, 0.98, 1)
            p["node"].setPos(pos)
            self.particles.append(p)

    def _plaster_building(self, building, dt):
        if building["plastered"]:
            return
        if self.mix <= 0:
            return
        to_b = building["root"].getPos(render) - self.robot_pos
        to_b.setZ(0)
        dist = to_b.length()
        if dist > PLASTER_RANGE:
            return
        forward = Vec3(math.cos(math.radians(self.robot_h)),
                       math.sin(math.radians(self.robot_h)), 0)
        if forward.dot(to_b.normalized()) < 0.4:
            return
        building["progress"] += PLASTER_RATE * dt
        self.mix = max(0, self.mix - MIX_DRAIN_RATE * dt)
        facade_pos = building["facade"].getPos(render)
        self._spawn_particles(facade_pos + Vec3(0, 0.06, random.uniform(0, building["root"].getZ(render))))
        if building["progress"] >= building["max"]:
            building["progress"] = building["max"]
            building["plastered"] = True
            building["facade"].setColor(0.92, 0.93, 0.95, 1)
            self.plastered_count += 1
            self.set_msg(f"Фасад готов: {building['name']}", 70)

    def _next_district(self):
        self.district_index += 1
        if self.district_index >= len(DISTRICTS):
            self.district_index = len(DISTRICTS) - 1
            self.set_msg("Все районы отштукатурены!", 120)
            return
        self._clear_city()
        self._build_city()
        self.robot_pos.set(0, 0, 0.9)
        self.robot.setPos(self.robot_pos)
        self.set_msg(f"Новый район: {DISTRICTS[self.district_index][0]}", 90)
        self.save_data()

    def _clear_city(self):
        for b in self.buildings:
            b["root"].removeNode()
        self.buildings = []
        self.cTrav.clearColliders()

    # ------------------------------------------------------------------ #
    # Update
    # ------------------------------------------------------------------ #
    def update(self, task):
        if self.menu_open:
            return Task.cont

        dt = self.clock.dt

        speed = 0.0
        if self.keyMap["forward"]:
            speed += ROBOT_SPEED
        if self.keyMap["back"]:
            speed -= ROBOT_SPEED
        rot = 0.0
        if self.keyMap["left"]:
            rot += ROBOT_ROT_SPEED
        if self.keyMap["right"]:
            rot -= ROBOT_ROT_SPEED

        self.robot_h = (self.robot_h + rot * dt) % 360.0
        self.robot.setH(self.robot_h)

        if speed != 0.0:
            rad = math.radians(self.robot_h)
            dx = math.cos(rad) * speed * dt
            dy = math.sin(rad) * speed * dt
            self.robot_pos.setX(self.robot_pos.getX() + dx)
            self.robot_pos.setY(self.robot_pos.getY() + dy)
            self.robot.setPos(self.robot_pos)

        self.cTrav.traverse(render)

        if self.keyMap["plaster"]:
            for b in self.buildings:
                self._plaster_building(b, dt)

        self._refresh_hud()

        if self.msg_timer > 0:
            self.msg_timer -= 1
            if self.msg_timer <= 0:
                self.hud_msg.setText("")

        done = sum(1 for b in self.buildings if b["plastered"])
        if done == self.total_buildings and self.total_buildings > 0:
            if self.district_index < len(DISTRICTS) - 1:
                self._next_district()
            else:
                self.hud_msg.setText("ВЕСЬ ГОРОД ОТШТУКАТУРЕН!")
                self.save_data()

        return Task.cont

    def camera_task(self, task):
        rad = math.radians(self.robot_h)
        cx = self.robot_pos.getX() - math.cos(rad) * self.camera_dist
        cy = self.robot_pos.getY() - math.sin(rad) * self.camera_dist
        cz = self.robot_pos.getZ() + self.camera_h
        self.camera.setPos(cx, cy, cz)
        self.camera.lookAt(self.robot_pos.getX(), self.robot_pos.getY(),
                           self.robot_pos.getZ() + 1.0)
        return Task.cont

    def particle_task(self, task):
        dt = self.clock.dt
        alive = []
        for p in self.particles:
            p["life"] -= dt
            if p["life"] <= 0:
                p["node"].removeNode()
                continue
            p["pos"] += p["vel"] * dt
            p["pos"].setZ(max(0, p["pos"].getZ()))
            p["node"].setPos(p["pos"])
            p["node"].setScale(0.15 * (p["life"] / 0.6))
            alive.append(p)
        self.particles = alive
        return Task.cont


def main():
    game = RobotPlasterer3D()
    game.run()


if __name__ == "__main__":
    main()
