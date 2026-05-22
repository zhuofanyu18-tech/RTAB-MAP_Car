# setup.py
from setuptools import setup
import os
from glob import glob

package_name = 'time_fix_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # 包含launch文件
        (os.path.join('share', package_name, 'launch'), 
         glob('launch/*.launch.py')),
        # 包含配置文件
        (os.path.join('share', package_name, 'config'), 
         glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='yu',
    maintainer_email='yu@todo.todo',
    description='时间戳修正功能包',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'time_fix_node = time_fix_pkg.time_fix_node:main',
            'scan_process = time_fix_pkg.scan_process:main',
            'imu_time_fix = time_fix_pkg.imu_time_fix:main',
        ],
    },
)