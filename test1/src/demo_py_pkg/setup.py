from setuptools import find_packages, setup

package_name = 'demo_py_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name+"/resource", ['resource/6d.jpg','resource/5d.jpg']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='yelle',
    maintainer_email='yelle@todo.todo',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'detect_srv=demo_py_pkg.detect_srv:main',
            'detect_client=demo_py_pkg.detect_client:main',
        ],
    },
)
