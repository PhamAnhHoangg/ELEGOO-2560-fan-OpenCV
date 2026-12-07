from glob import glob

from setuptools import setup

package_name = "face_fan_ros"

setup(
    name=package_name,
    version="1.5.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/urdf", glob("urdf/*.urdf")),
        ("share/" + package_name + "/meshes", glob("meshes/*.stl")),
        ("share/" + package_name + "/rviz", glob("rviz/*.rviz")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="PhamAnhHoangg",
    maintainer_email="115411404+PhamAnhHoangg@users.noreply.github.com",
    description="ROS 2 face-following fan for the ELEGOO Mega 2560",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "face_detector = face_fan_ros.face_detector:main",
            "fan_controller = face_fan_ros.fan_controller:main",
            "mega_bridge = face_fan_ros.mega_bridge:main",
        ],
    },
)
