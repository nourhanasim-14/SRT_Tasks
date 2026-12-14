from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'worm_game'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='asim-moustafa',
    maintainer_email='nourhanasim@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
                        'game_manager = worm_game.game_manager:main',
                        'hunt_server = worm_game.hunt_server:main',
                        'hunt_client = worm_game.hunt_client:main',
        ],
    },
)
