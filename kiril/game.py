from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    LineSegs, NodePath, AmbientLight, DirectionalLight, PointLight,
    VBase4, TransparencyAttrib
)
from direct.task import Task
import math

class SolarSystem(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)
        self.disable_mouse()

        # ====== Настройки текстур ======
        default_tex = "models/Sphere/textures/R.jpg"

        # ====== Солнце ======
        self.sun = loader.loadModel("models/Sphere/Sphere")
        self.sun.reparentTo(render)
        self.sun.setScale(2.0)
        self.sun.setPos(0, 0, 0)
        self.sun.setColor(1, 1, 0, 1)

        # ====== Освещение ======
        ambient = AmbientLight("ambient")
        ambient.setColor(VBase4(0.15, 0.15, 0.15, 1))
        render.setLight(render.attachNewNode(ambient))

        # directional = DirectionalLight("dir_light")
        # directional.setColor(VBase4(1.0, 0.95, 0.85, 1))
        # dir_np = render.attachNewNode(directional)
        # dir_np.setHpr(0, -10, 0)
        # render.setLight(dir_np)

        plight = PointLight("sun_light")
        plight.setColor(VBase4(10.0, 10.95, 10.8, 1))
        plight.setAttenuation((5000, 0, 0))
        plight_np = self.sun.attachNewNode(plight)
        render.setLight(plight_np)

        # ====== Планеты (name, distance, size, orbit_speed, rotation_speed, texture, axis_tilt) ======
        planet_data = [
            ("Mercury", 10, 0.15, 4.15, 10.0, default_tex, 0),
            ("Venus",   14, 0.24, 1.62, -1.6, default_tex, 177.4),
            ("Earth",   20, 0.30, 1.0,  30.0, default_tex, 23.44),
            ("Mars",    24, 0.20, 0.53, 24.0, default_tex, 25.19),
            ("Jupiter", 32, 0.70, 0.084, 120.0, default_tex, 3.13),
            ("Saturn",  40, 0.60, 0.034, 90.0, default_tex, 26.7),
            ("Uranus",  48, 0.50, 0.029, -30.0, default_tex, 97.77),
            ("Neptune", 56, 0.48, 0.023, 50.0, default_tex, 28.32)
        ]

        self.planets = []
        for name, dist, size, orbit_speed, rot_speed, tex, axis_tilt in planet_data:
            p = loader.loadModel("models/Sphere/Sphere")
            p.reparentTo(render)
            p.setScale(size)
            p.setPos(dist, 0, 0)
            p.setP(axis_tilt)
            try:
                p.setTexture(loader.loadTexture(tex), 1)
            except Exception:
                pass

            info = {
                "name": name,
                "node": p,
                "distance": dist,
                "orbit_speed": orbit_speed,
                "orbit_angle": 0.0,
                "rotation_speed": rot_speed,
                "axis_tilt": axis_tilt
            }

            # Кольцо Сатурна: привязка к render, наклон фиксирован
            if name == "Saturn":
                ring = loader.loadModel("models/Sphere/Sphere")
                ring.reparentTo(render)
                ring.setScale(1.6, 1.6, 0.03)
                ring.setHpr(0, 26.7, 0)
                ring.setTransparency(TransparencyAttrib.MAlpha)
                ring.setColor(0.95, 0.9, 0.8, 0.7)
                info["ring"] = ring

            self.planets.append(info)

        # ====== Орбиты ======
        self.orbits = []
        for p in self.planets:
            orbit = self.create_orbit(p["distance"], segments=140, color=(1,1,1,0.25))
            self.orbits.append(orbit)

        # ====== Луна ======
        self.moon = loader.loadModel("models/Sphere/Sphere")
        self.moon.reparentTo(render)
        self.moon.setScale(0.08)
        try:
            self.moon.setTexture(loader.loadTexture(default_tex), 1)
        except Exception:
            pass
        self.moon_distance = 2.2
        self.moon_angle = 0.0
        self.moon_orbit_speed = 13.0

        # ====== Камера ======
        self.camDistance = 80
        self.camAngleX = 30
        self.camAngleY = 0
        self.update_camera()

        # ====== Управление ======
        self.lastMouseX = None
        self.lastMouseY = None
        self.accept("mouse3", self.start_rotate)
        self.accept("mouse3-up", self.stop_rotate)
        self.taskMgr.add(self.mouse_task, "MouseTask")
        self.accept("wheel_up", self.zoom_in)
        self.accept("wheel_down", self.zoom_out)
        self.speed_factor = 10.0
        self.rotation_factor = 1.0
        self.accept("arrow_up", self.increase_speed)
        self.accept("arrow_down", self.decrease_speed)
        self.accept("p", self.toggle_pause)
        self.paused = False

        # ====== Обновление ======
        self.taskMgr.add(self.update, "UpdatePlanets")

    # ====== Орбиты ======
    def create_orbit(self, radius, segments=100, color=(1,1,1,0.3)):
        ls = LineSegs()
        ls.setColor(color[0], color[1], color[2], color[3])
        for i in range(segments+1):
            ang = 2*math.pi*(i/segments)
            x = radius*math.cos(ang)
            y = radius*math.sin(ang)
            if i==0:
                ls.moveTo(x, y, 0)
            else:
                ls.drawTo(x, y, 0)
        node = NodePath(ls.create())
        node.reparentTo(render)
        return node

    # ====== Обновление ======
    def update(self, task):
        if self.paused:
            return Task.cont
        dt = globalClock.getDt()

        for p in self.planets:
            # Орбита
            p["orbit_angle"] += p["orbit_speed"] * dt * self.speed_factor
            rad = math.radians(p["orbit_angle"])
            x = p["distance"] * math.cos(rad)
            y = p["distance"] * math.sin(rad)
            p["node"].setPos(x, y, 0)

            # Вращение вокруг своей оси
            p["node"].setH(p["node"].getH() + p["rotation_speed"]*dt*self.rotation_factor)

            # Кольцо Сатурна: только позиция обновляется
            if "ring" in p:
                p["ring"].setPos(p["node"].getPos())

        # Луна вокруг Земли
        earth = next((pp for pp in self.planets if pp["name"]=="Earth"), None)
        if earth:
            self.moon_angle += self.moon_orbit_speed*dt*self.speed_factor*0.7
            rad_m = math.radians(self.moon_angle)
            ex, ey, ez = earth["node"].getPos(render)
            mx = ex + self.moon_distance*math.cos(rad_m)
            my = ey + self.moon_distance*math.sin(rad_m)
            mz = ez
            self.moon.setPos(mx, my, mz)
            self.moon.setH(self.moon.getH() + 20.0*dt)

        return Task.cont

    # ====== Камера ======
    def update_camera(self):
        x = self.camDistance * math.sin(math.radians(self.camAngleX)) * math.cos(math.radians(self.camAngleY))
        y = -self.camDistance * math.sin(math.radians(self.camAngleX)) * math.sin(math.radians(self.camAngleY))
        z = self.camDistance * math.cos(math.radians(self.camAngleX))
        self.camera.setPos(x, y, z)
        self.camera.lookAt(0, 0, 0)

    # ====== Мышь ======
    def start_rotate(self):
        if self.mouseWatcherNode.hasMouse():
            self.lastMouseX = self.mouseWatcherNode.getMouseX()
            self.lastMouseY = self.mouseWatcherNode.getMouseY()

    def stop_rotate(self):
        self.lastMouseX = None
        self.lastMouseY = None

    def mouse_task(self, task):
        if self.mouseWatcherNode.hasMouse() and self.lastMouseX is not None:
            mx = self.mouseWatcherNode.getMouseX()
            my = self.mouseWatcherNode.getMouseY()
            dx = mx - self.lastMouseX
            dy = my - self.lastMouseY
            self.camAngleY += dx*100
            self.camAngleX -= dy*100
            self.camAngleX = max(5,min(85,self.camAngleX))
            self.update_camera()
            self.lastMouseX = mx
            self.lastMouseY = my
        return Task.cont

    # ====== Зум ======
    def zoom_in(self):
        self.camDistance = max(8, self.camDistance-6)
        self.update_camera()

    def zoom_out(self):
        self.camDistance += 6
        self.update_camera()

    # ====== Управление скоростью ======
    def increase_speed(self):
        self.speed_factor *= 2.0
        print(f"speed_factor = {self.speed_factor}")

    def decrease_speed(self):
        self.speed_factor = max(0.125, self.speed_factor/2.0)
        print(f"speed_factor = {self.speed_factor}")

    def toggle_pause(self):
        self.paused = not self.paused
        print("Paused" if self.paused else "Resumed")


if __name__ == "__main__":
    app = SolarSystem()
    app.run()
