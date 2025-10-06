import argparse
import asyncio
import logging

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

logger = logging.getLogger(__name__)

TARGET_NAME = "XL0801"
devices = {}
def extract_temperature(manufacturer_data: dict):
    for _, data in manufacturer_data.items():
        if len(data) >= 7:
            d = data.hex()
            temp = int(d[0:4], 16)
            temperature = float(temp) / 10.0 
            humidity = int(d[4:6], 16)
            return temperature, humidity
    return None

def temperature_callback(device: BLEDevice, adv: AdvertisementData):
    name = device.name or adv.local_name or "Unknown"
    if TARGET_NAME not in name:
        return
    if name: 
        devices[name] = (device.address, adv.manufacturer_data)

    for device, (adv_name, data) in devices.items():
        temp, humidity = extract_temperature(data)
        if temp is not None:
            # print(adv)
            logger.info(f"{adv_name} | {device} → 🌡️ 温度: {temp:.2f}°C -> 湿度: {humidity:.2f}% -> {str(data[2305].hex()[0:6])}")

class Args(argparse.Namespace):
    macos_use_bdaddr: bool
    services: list[str]
    debug: bool

async def main(args: Args):
    scanner = BleakScanner(
        detection_callback=temperature_callback,
        service_uuids=args.services,
        cb={"use_bdaddr": args.macos_use_bdaddr},
    )

    logger.info(f"📡 正在监听 '{TARGET_NAME}' 的广播...")

    while True:
        logger.debug("Restarting scanner...")
        async with scanner:
            await asyncio.sleep(5.0)  # 每次开启5秒，自动重启避免部分蓝牙堆栈问题

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--macos-use-bdaddr",
        action="store_true",
        help="When true use Bluetooth address instead of UUID on macOS",
    )
    parser.add_argument(
        "--services",
        metavar="<uuid>",
        nargs="*",
        help="UUIDs of one or more services to filter for",
    )
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="Sets the logging level to debug",
    )

    args = parser.parse_args(namespace=Args())

    log_level = logging.DEBUG if args.debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)-15s %(name)-12s %(levelname)s: %(message)s",
    )

    asyncio.run(main(args))
