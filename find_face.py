import asyncio

from mini import mini_sdk as MiniSdk
from mini.apis.api_action import MoveRobot, MoveRobotDirection, MoveRobotResponse
from mini.apis.base_api import MiniApiResultType
from mini.apis.api_observe import ObserveFaceDetect
from mini.apis.api_sound import StartPlayTTS
from mini.dns.dns_browser import WiFiDevice
from mini.pb2.codemao_facedetecttask_pb2 import FaceDetectTaskResponse
from test_connect import test_connect, shutdown
from test_connect import test_get_device_by_name, test_start_run_program
from mini.dns.dns_browser import WiFiDevice
from test_connect import test_get_device_by_name

face_detected = False
stop_event = asyncio.Event()
direction = MoveRobotDirection.LEFTWARD

async def turn():
    block: MoveRobot = MoveRobot(step=3, direction=direction)
    (resultType, response) = await block.execute()

    print(f'test_move_robot result:{response}')

    assert resultType == MiniApiResultType.Success, 'test_move_robot timetout'
    assert response is not None and isinstance(response, MoveRobotResponse), 'test_move_robot result unavailable'
    assert response.isSuccess, 'move_robot failed'

async def face_detect():
    observer: ObserveFaceDetect = ObserveFaceDetect()

    def handler(msg: FaceDetectTaskResponse):
        global face_detected
        print(f"{msg}")
        if msg.isSuccess and msg.count:
            face_detected = True
            asyncio.create_task(reset_face())
            observer.stop()
            asyncio.create_task(__tts(msg.count))

    observer.set_handler(handler)
    observer.start()

    while not face_detected:
        await asyncio.sleep(0.2)

async def __tts(count):
    await StartPlayTTS(text=f'{count} person detected!').execute()

async def reset_face():
    await asyncio.sleep(2)
    global face_detected
    face_detected = False
    asyncio.create_task(face_detect())

async def movement_loop():
    global direction
    global face_detected
    while True:
        if face_detected:
            await asyncio.sleep(0.1)
            continue
        elif direction == MoveRobotDirection.LEFTWARD:
            await turn()
            await asyncio.sleep(1)
            direction = MoveRobotDirection.RIGHTWARD
        elif direction == MoveRobotDirection.RIGHTWARD:
            await turn()
            await asyncio.sleep(1)
            direction = MoveRobotDirection.LEFTWARD
        
async def main():
    device: WiFiDevice = await test_get_device_by_name()
    if device:
        await MiniSdk.connect(device)
        await MiniSdk.enter_program()
        asyncio.create_task(face_detect())
        asyncio.create_task(movement_loop())
        await asyncio.Event().wait()
        await MiniSdk.quit_program()
        await MiniSdk.release()


if __name__ == '__main__':
    asyncio.run(main())