# Copyright 2020 Open Source Robotics Foundation, Inc.
# All rights reserved.
#
# Software License Agreement (BSD License 2.0)
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions
# are met:
#
# * Redistributions of source code must retain the above copyright
#   notice, this list of conditions and the following disclaimer.
# * Redistributions in binary form must reproduce the above
#   copyright notice, this list of conditions and the following
#   disclaimer in the documentation and/or other materials provided
#   with the distribution.
# * Neither the name of {copyright_holder} nor the names of its
#   contributors may be used to endorse or promote products derived
#   from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS
# FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
# COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT,
# INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING,
# BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
# LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
# LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN
# ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

"""Launch the ublox gps node in a composable container with c94-m8p configuration."""

import os

import ament_index_python.packages

from launch import LaunchDescription
from launch.actions import RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit
from launch_ros.actions import ComposableNodeContainer
from launch_ros.descriptions import ComposableNode

import yaml

TOPICS = [
    '~/fix', '~/fix_velocity', '~/navpvt', 'aidalm', 'aideph', 'aidhui', 'esfins',
    'esfmeas', 'esfraw', 'esfstatus', 'hnrpvt', 'imu_meas', 'interrupt_time', 'monhw',
    'navatt', 'navclock', 'navcov', 'navheading', 'navinfo', 'navposecef', 'navposllh',
    'navrelposned', 'navsol', 'navstate', 'navstatus', 'navsvin', 'navsvinfo',
    'navtimegps', 'navtimeutc', 'navvelned', 'nmea', 'rxmalm', 'rxmeph', 'rxmraw',
    'rxmrtcm', 'rxmsfrb', 'timtm2',
]
REMAPPINGS = [(topic, '/sensing/ublox/output/' + topic.replace('~/', '')) for topic in TOPICS]
REMAPPINGS.append(('/rtcm', '/sensing/ntrip_client/output/rtcm'))


def generate_launch_description():
    config_directory = os.path.join(
        ament_index_python.packages.get_package_share_directory('ublox_gps'),
        'config')
    param_config = os.path.join(config_directory, 'c94_m8p_rover.yaml')
    with open(param_config, 'r') as f:
        params = yaml.safe_load(f)['ublox_gps_node']['ros__parameters']

    # Respawn the container when it exits so a transient ublox crash does not
    # take down the whole system. Set RESPAWN_NODES=0 to disable.
    respawn = bool(int(os.getenv('RESPAWN_NODES', '1')))
    respawn_delay = float(os.getenv('RESPAWN_DELAY', '5'))

    # Each start has a container name of its own: DDS keeps the service of a killed container for
    # some 20 s, and a request to load the node would go there.
    def start(count):
        container = ComposableNodeContainer(
            name='ublox_gps_container_' + str(count),
            namespace='',
            package='capa_components',
            executable='capa_component_container',
            composable_node_descriptions=[
                ComposableNode(
                    package='ublox_gps',
                    plugin='ublox_node::UbloxNode',
                    name='ublox_gps_node',
                    parameters=[params],
                    remappings=REMAPPINGS),
            ],
            output='both',
        )
        if not respawn:
            return [container]
        return [container, RegisterEventHandler(OnProcessExit(
            target_action=container,
            on_exit=lambda event, context: None if context.is_shutdown else [
                TimerAction(period=respawn_delay, actions=start(count + 1))]))]

    return LaunchDescription(start(0))
