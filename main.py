# Ultrasonic (ปรับ Pin ตามที่คุณต่อจริง)
trig = machine.Pin(5, machine.Pin.OUT)
echo = machine.Pin(18, machine.Pin.IN)

# Servo (S1 บน Motion 2350 Pro มักจะเป็น GP12)
servo_pwm = machine.PWM(machine.Pin(12))
servo_pwm.freq(50)

# --- 2. ตัวแปรAสำหรับ PID (ส่วนที่ต้องจูน) ---
target_dist = 13.1  # เป้าหมาย: บอลอยู่ที่ 10 cm
kp = 2.44            # ปรับให้คานเอียงตามระยะ (ลองเริ่มจาก 1.0)
kd = 0.05
ki = 0.00005# ปรับเพื่อลดการแกว่ง (ลองเริ่มจาก 0.5)

INTEGRAL_LIMIT = 20.0
integral = 0.0
last_error = 0
center_angle = 90   # มุมที่คานขนานพื้นพอดี (ต้องหาค่าจริงเอง)

# --- 3. Function การทำงาน ---

def get_distance():
    """อ่านค่าระยะทางจาก Ultrasonic (หน่วย cm)"""
    trig.low()
    utime.sleep_us(2)
    trig.high()
    utime.sleep_us(10)
    trig.low()
   
    # รอจนกว่า Echo จะเป็น 1
    timeout = utime.ticks_us()
    while echo.value() == 0:
        if utime.ticks_diff(utime.ticks_us(), timeout) > 20000: # กันค้าง
            return 0
        sig_off = utime.ticks_us()
       
    # รอจนกว่า Echo จะกลับเป็น 0
    while echo.value() == 1:
        sig_on = utime.ticks_us()
       
    time_passed = utime.ticks_diff(sig_on, sig_off)
    distance = (time_passed * 0.0343) / 2
    return distance

def control_servo(angle):
    """สั่ง Servo 16-bit ตามองศา (0-180)"""
    # จำกัดมุมไม่ให้คานเอียงจนของหลุด (เช่น 70-110 องศา)
    angle = max(80, min(100, angle))
   
    # คำนวณ duty สำหรับ RP2350 (0.5ms - 2.5ms)
    # duty_u16: 0 องศา ~ 1638, 180 องศา ~ 8192
    duty = int((angle / 180 * (8192 - 1638)) + 1638)
    servo_pwm.duty_u16(duty)

def pid_logic(current_pos):
    """คำนวณการเอียงคานเพื่อรักษาความสมดุล"""
    global last_error, integral
   
    error = target_dist - current_pos
    
    integral += error
    integral = max(-INTEGRAL_LIMIT, min(INTEGRAL_LIMIT, integral))
   
    # ส่วนต่างความเร็ว (Derivative) ช่วยเบรกไม่ให้บอลกลิ้งเลยจุดกลาง
    derivative = error - last_error
   
    # คำนวณ Output (มุมที่จะปรับเพิ่มหรือลดจากจุดกึ่งกลาง)
    output = (error * kp) + (derivative * kd)
   
    last_error = error
    return center_angle + output

# ... (โค้ดส่วนบนเหมือนเดิม ทั้งการตั้งค่า Pin และ Function ต่างๆ) ...

# --- 4. Main Loop ---
print("---------------------------------")
print("Ball Balance System Initializing")
print("---------------------------------")

control_servo(center_angle)
utime.sleep(2)

while True:
    # 1. อ่านค่าระยะทาง (อ่าน 3 ครั้งแล้วหาค่าเฉลี่ยเพื่อความนิ่ง)
    raw_dist = get_distance()
   
    # 2. ตรวจสอบว่าค่าที่อ่านได้อยู่ในช่วงคาน (0-20 cm)
    if 0 < raw_dist <= 25: # เผื่อระยะขอบคานไว้นิดหน่อย
       
        # 3. คำนวณ PID
        target_angle = pid_logic(raw_dist)
       
        # 4. สั่งงาน Servo
        control_servo(target_angle)
       
        # 5. แสดงผลบน Serial Monitor (Thonny Shell)
        # ใช้สัญลักษณ์ | เพื่อให้ดูระยะทางแบบกราฟิกคร่าวๆ ได้
        visual_bar = "-" * int(raw_dist) + "O"
        print("Dist: {:5.2f} cm | Angle: {:5.1f} | [{:<25}]".format(raw_dist, target_angle, visual_bar))
       
    else:
        # กรณีลูกบอลไม่อยู่บนคาน หรือ Ultrasonic อ่านพลาด
        print("Out of Range! (Ball missing?)")
        control_servo(center_angle) # คืนค่าคานขนานพื้น
       
    utime.sleep_ms(50) # ปรับความเร็วการแสดงผล (20Hz)

อันนี้คือโค้ดภาษาอะไร