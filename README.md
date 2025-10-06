## 目博士XL0801 蓝牙温湿度计拆解及接入HAOS

购自PDD, 分两个版本, sunri 和 米家版. 本次购置sunri版.

| ![200](./imgs/version-mihome.jpg) | ![200](./imgs/version-sunri.jpg) |
| ------------------------------------------- | ----------------------------------------- |
| 米家版                                         | sunri版                                    |
| 11.7￥                                       | 16.1￥                                   |

温度范围 -10°C ~ 50°C

湿度范围 10%RH ~ 90%RH

号称测量精度 0.1°C.

### 1. 拆解 

TODO, 但是是用的某国产黑胶封装MCU+热敏电阻+某湿度传感器. 

### 2. BLE通信

下载`sunri`, 注册账号后才可以搜索并连接温度计, 没有配对过程.

尝试使用`nRF Connect For Android`搜索设备, 发现设备不可配对. 

多次采集并记录广播包中的Raw Data.
```
0x0201040709584C30383031 0CFF0109012231 ED68010459A1
0x0201040709584C30383031 0CFF0109012A2E ED68010459A1
0x0201040709584C30383031 0CFF010901322A ED68010459A1
0x0201040709584C30383031 0CFF0109014626 ED68010459A1
```

| LEN | TYPE | VALUE                           | MEANING                                                      |
| --- | ---- | ------------------------------- | ------------------------------------------------------------ |
| 2   | 0x01 | 0x04                            | Flags, LE General Discoverable Mode + BR/EDR Not Supported   |
| 7   | 0x09 | 0x584C30383031                  | Complete Local Name, XL0801                                  |
| 12  | 0xFF | 0x0CFF01 0901 2231 ED68010459A1 | Manufacturer Specific Data, 此处为Data + MAC, 厂商ID为0x0901(2305) |

可以看到只有厂商数据中的后6位在发生变化.

对照温度计显示的数值和规格, 不难推测得出6位中后2位为湿度, 前4位为温度, 第一位*可能*为符号位.

```
0138 24 --> 31.2 36 
013a 21 --> 31.7 33
0141 21 --> 32.6 33
014a 21 --> 33.0 33
014e 21 --> 33.4 33
0152 20 --> 34.2 32
0159 1f --> 34.8 31
015c 20 --> 35.0 32 
```

如果有Linux环境+蓝牙适配器, 可以使用本项目中的`main.py`脚本进行扫描, 需要安装`bleak`包.

### 3. 添加到HAOS
使用ESPHome, 配合esp32-c3, 部分配置文件片段如下:
```yaml
esp32_ble_tracker:

on_ble_advertise:
  - mac_address: "ED:68:01:03:D6:65"
    then:
      - lambda: |-
        for (auto data : x.get_manufacturer_datas()) {
          if (data.data.size() >= 6) {
          int16_t temp_raw = (int16_t)((data.data[0] << 8) | data.data[1]);
          float temperature = temp_raw / 10.0;
          uint8_t humidity = data.data[2];
          id(temp1).publish_state(temperature);
          id(humi1).publish_state(humidity);
            }
          }

sensor:  
  - platform: template
    name: "XL0801 Meter 1 Temperature"
    id: temp1
    unit_of_measurement: "°C"
    accuracy_decimals: 1
    icon: "mdi:thermometer"
  - platform: template
    name: "XL0801 Meter 1 Humidity"
    id: humi1
    unit_of_measurement: "%"
    accuracy_decimals: 0
    icon: "mdi:water-percent"

```

最终效果如下:
![](./imgs/haos-log.png)
![](./imgs/haos-img.png)