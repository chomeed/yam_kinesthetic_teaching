"""One YAM arm in a fixed pose, drawn with MuJoCo. Only the gripper moves."""
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import mujoco.viewer

YAM = Path(__file__).resolve().parent / "yam"
ARM_POSE = (0, 1.1, 1.1, 0, 0, 0)  # joints 1 to 6, radians
STROKE = 0.0475  # metres each fingertip travels; the model is closed at 0


def load_model():
    root = ET.parse(YAM / "yam.urdf").getroot()
    for link in root.iter("link"):  # drawing only, so no collision shapes
        for shape in link.findall("collision"):
            link.remove(shape)
        rgba = ".15 .45 .9 1" if link.get("name").startswith("tip_") else None
        for color in link.iter("color"):
            if rgba or color.get("rgba").startswith("0.02"):
                color.set("rgba", rgba or ".16 .17 .19 1")
    ET.SubElement(ET.SubElement(root, "mujoco"), "compiler", meshdir=str(YAM),
                  strippath="false", discardvisual="false", fusestatic="false")
    spec = mujoco.MjSpec.from_string(ET.tostring(root, encoding="unicode"))
    spec.visual.headlight.ambient = [.45] * 3
    spec.visual.headlight.diffuse = [.6] * 3
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
                     builtin=mujoco.mjtBuiltin.mjBUILTIN_FLAT, width=64, height=384,
                     rgb1=[.82, .86, .9], rgb2=[.82, .86, .9])
    spec.worldbody.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, size=[1, 1, .1],
                            rgba=[.62, .67, .72, 1])
    spec.worldbody.add_light(pos=[.6, -.8, 1.6], dir=[-.3, .5, -1])
    return spec.compile()


class Sim:
    def __init__(self):
        self.model = load_model()
        self.data = mujoco.MjData(self.model)
        self.data.qpos[:6] = ARM_POSE
        self.pose(0)

    def pose(self, value):
        """0 = open, 1 = closed."""
        self.data.qpos[6:8] = STROKE * (1 - value)
        mujoco.mj_forward(self.model, self.data)

    def aim(self, camera):
        camera.lookat[:] = self.data.body("tcp").xpos - [.06, 0, 0]
        camera.distance, camera.azimuth, camera.elevation = .5, 215, -38

    def __enter__(self):
        before = set(threading.enumerate())
        self.viewer = mujoco.viewer.launch_passive(self.model, self.data,
                                                   show_left_ui=False, show_right_ui=False)
        self.threads = set(threading.enumerate()) - before
        self.aim(self.viewer.cam)
        return self

    def __exit__(self, *_):
        self.viewer.close()
        for t in self.threads:  # quitting while the window is still closing crashes
            t.join(timeout=3)

    def show(self, value):
        """Draw the gripper. False once the window is closed."""
        if not self.viewer.is_running():
            return False
        with self.viewer.lock():
            self.pose(value)
        self.viewer.sync()
        return True
