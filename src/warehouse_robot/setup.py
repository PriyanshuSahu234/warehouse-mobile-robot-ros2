from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'warehouse_robot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # (os.path.join('share', package_name, 'action'), glob('action/*.action')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='priyanshu',
    maintainer_email='priyanshu@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'robot_node = warehouse_robot.robot_node:main',
            'health_monitor = warehouse_robot.health_monitor:main',
            'battery_monitor = warehouse_robot.battery_monitor:main',
            'emergency_stop = warehouse_robot.emergency_stop:main',
        ],
    },
)
