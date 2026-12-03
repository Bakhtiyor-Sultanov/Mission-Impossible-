from machine import Pin, PWM, I2C
import time
import struct
import sys, select
import math
import network, socket, hashlib, binascii

# ========= Моторы — САМЫМ ПЕРВЫМ, сразу в 0 =========
PINS = [6, 7, 44, 5]                      # GPIO для M1, M2, M3, M4
motors = [PWM(Pin(g), freq=20000, duty_u16=0) for g in PINS]

def stop_all():
    for m in motors:
        m.duty_u16(0)

stop_all()

# ========= Настройки =========
MOTORS_ON = True
MAX_PCT = 80
STOP_ANGLE = 45

MPU = 0x68
throttle_tohold = 0

Kp = 0.168
Ki = 0.085
Kd = 0.038

Kyaw=0.45
Kyaw_i=0.3
YAW_I_MAX = 10          # I по yaw даёт не больше 10% мощности

Kopilka_blocker = 15    # I даёт не больше 15% мощности
I_MIN_THROTTLE = 38     # ниже этого газа копилка не копит и обнуляется
ACC_TAU = 1          # за сколько секунд угол подтягивается к акселерометру
PRINT_EVERY = 20        # печать раз в столько шагов цикла
CAL_SAMPLES = 700       # калибровка с телефона: ~2 с замеров
CAL_MAX_STD = 1.0       # если гироскоп «дрожит» сильнее (°/с) — дрон двигали, калибровка не принимается
CAL_FILE = "calib.txt"  # сюда сохраняется калибровка, при включении читается отсюда

# ========= Телефон (свой пульт в браузере) =========
WIFI_NAME = "DRONE_Study_Project"
WIFI_PASS = "12345678"
MAX_TILT = 25           # стик до упора = наклон 25°
MAX_YAW_RATE = 90       # газ-стик вбок до упора = поворот 90°/с
STICK_YAW_SIGN = 1      # газ-стик вправо → нос вправо. Если наоборот — поставь -1
STICK_PITCH_SIGN = 1    # стик вверх → нос вниз. Если наоборот — поставь -1
STICK_ROLL_SIGN = 1    # стик вправо → правый бок вниз. Если наоборот — поставь 1
LINK_TIMEOUT_MS = 500   # нет команд дольше → газ 0, моторы стоп
good_persentage=30
def Kob(thrust): 
    koef = 1 /(1 + (thrust/good_persentage)**10)**(1/10)
    return koef
# Оси гироскопа. Нужно: опустил нос → angle_x растёт; опустил левый бок → angle_y растёт
SWAP_XY = True
SIGN_X = -1
SIGN_Y = -1

# ========= Ввод с компьютера без остановки цикла =========
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

# ========= Светодиод (горит от 0) =========
led = Pin(21, Pin.OUT)
led.value(0)

def blink_forever(period):
    while True:
        led.value(not led.value())
        time.sleep(period)

# ========= Страница пульта (её открывает Safari) =========
PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>Drone</title>
<style>
html,body{margin:0;height:100%;background:#111;color:#eee;font-family:-apple-system,sans-serif;overflow:hidden;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
#top{position:absolute;top:10px;left:0;right:0;text-align:center;font-size:18px}
#st{font-weight:bold;color:#f55}
#tel{font-family:monospace;font-size:13px;color:#aaa;margin-top:4px}
#stop{position:absolute;left:50%;bottom:20px;transform:translateX(-50%);width:150px;height:70px;border-radius:16px;border:0;background:#d22;color:#fff;font-size:24px;font-weight:bold}
#thr{position:absolute;left:30px;bottom:30px;width:90px;height:65vh;border-radius:16px;background:#222;border:2px solid #444}
#fill{position:absolute;left:0;right:0;bottom:0;height:0;background:#2a7;border-radius:14px}
#thrtxt{position:absolute;top:-26px;width:100%;text-align:center}
#yawm{position:absolute;left:50%;bottom:-22px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:#fa3}
#joy{position:absolute;right:30px;bottom:30px;width:65vh;height:65vh;border-radius:50%;background:#222;border:2px solid #444}
#knob{position:absolute;width:36%;height:36%;left:32%;top:32%;border-radius:50%;background:#58f}
#rot{display:none}
#calbtn{position:absolute;left:84px;top:10px;padding:8px 14px;border-radius:10px;border:2px solid #fa3;background:#321;color:#fc8;font-size:16px;font-weight:bold}
#msg{font-size:14px;color:#fc8;margin-top:2px}
#pidbtn{position:absolute;left:12px;top:10px;padding:8px 14px;border-radius:10px;border:2px solid #58f;background:#123;color:#9bf;font-size:16px;font-weight:bold}
#pid{display:none;position:absolute;left:140px;top:58px;width:calc(100vw - 65vh - 200px);box-sizing:border-box;background:#1b1b1b;border:2px solid #333;border-radius:14px;padding:6px 10px;z-index:5}
.row{display:flex;align-items:center;gap:6px;height:34px}
.row b{width:38px;font-size:15px}
.row input[type=range]{flex:1}
.row span{width:50px;text-align:right;font-family:monospace;font-size:15px}
.row button{width:34px;height:28px;border-radius:8px;border:0;background:#333;color:#eee;font-size:18px}
@media (orientation:portrait){#rot{display:flex;position:fixed;inset:0;background:#111;align-items:center;justify-content:center;font-size:22px;text-align:center;z-index:9}}
</style></head><body>
<div id="top"><span id="st">нет связи</span><div id="tel"></div><div id="msg"></div></div>
<div id="thr"><div id="thrtxt">газ 0%</div><div id="fill"></div><div id="yawm"></div></div>
<div id="joy"><div id="knob"></div></div>
<button id="stop">СТОП</button>
<button id="pidbtn">PID</button>
<button id="calbtn">КАЛИБР</button>
<div id="pid"></div>
<div id="rot">Поверни телефон<br>горизонтально</div>
<script>
var thr=0,rx=0,py=0,yw=0,ws=null;
var st=document.getElementById('st'),tel=document.getElementById('tel');
var thrEl=document.getElementById('thr'),fill=document.getElementById('fill'),thrtxt=document.getElementById('thrtxt');
var joy=document.getElementById('joy'),knob=document.getElementById('knob');
function setSt(t,c){st.textContent=t;st.style.color=c;}
function conn(){
  ws=new WebSocket('ws://'+location.host+'/ws');
  ws.onopen=function(){setSt('связь есть','#fd5');};
  ws.onclose=function(){setSt('нет связи','#f55');setTimeout(conn,700);};
  ws.onerror=function(){try{ws.close();}catch(e){}};
  ws.onmessage=function(e){
    var a=e.data.split(',');
    if(a[0]!='T')return;
    if(a[4]=='tel')setSt('ГАЗ ТВОЙ','#5d5');
    else setSt('опусти газ в 0','#fd5');
    tel.textContent='x '+a[1]+'  y '+a[2]+'  g '+a[3]+'  M '+a.slice(5).join(' ');
  };
}
conn();
setInterval(function(){
  if(ws&&ws.readyState==1)ws.send('C,'+thr.toFixed(3)+','+rx.toFixed(3)+','+py.toFixed(3)+','+yw.toFixed(3));
},40);
function showThr(){fill.style.height=(thr*100)+'%';thrtxt.textContent='газ '+Math.round(thr*100)+'%';}
function bind(el,move,up){
  var id=null;
  el.addEventListener('pointerdown',function(e){id=e.pointerId;el.setPointerCapture(id);move(e);e.preventDefault();});
  el.addEventListener('pointermove',function(e){if(e.pointerId===id)move(e);});
  function end(e){if(e.pointerId===id){id=null;if(up)up();}}
  el.addEventListener('pointerup',end);
  el.addEventListener('pointercancel',end);
}
var yawm=document.getElementById('yawm'),x0=null;
function showYaw(){yawm.style.left=(50+yw*80)+'%';}
bind(thrEl,function(e){
  var r=thrEl.getBoundingClientRect();
  thr=Math.max(0,Math.min(1,(r.bottom-e.clientY)/r.height));
  if(x0===null)x0=e.clientX;                       // поворот считаем от места, где коснулся
  var dx=e.clientX-x0;dx=Math.abs(dx)<10?0:dx-10*Math.sign(dx);   // мёртвая зона 10px
  yw=Math.max(-1,Math.min(1,dx/70));               // вбок = поворот
  showThr();showYaw();
},function(){x0=null;yw=0;showYaw();});            // отпустил — поворот 0, газ остаётся
bind(joy,function(e){
  var r=joy.getBoundingClientRect(),R=r.width/2;
  var dx=(e.clientX-r.left-R)/R,dy=(e.clientY-r.top-R)/R;
  var d=Math.sqrt(dx*dx+dy*dy);if(d>1){dx/=d;dy/=d;}
  rx=dx;py=-dy;
  knob.style.left=(32+dx*32)+'%';knob.style.top=(32+dy*32)+'%';
},function(){rx=0;py=0;knob.style.left='32%';knob.style.top='32%';});
document.getElementById('stop').addEventListener('pointerdown',function(e){
  thr=0;yw=0;showThr();showYaw();
  if(ws&&ws.readyState==1)ws.send('S');
  e.preventDefault();
});

// ---- PID панель ----
var P=[['kp','Kp',0,1,0.002],['ki','Ki',0,0.5,0.005],['kd','Kd',0,0.3,0.001],['kob','Kob(throttle_tohold)',0,30,1],['tau','tau',0.05,2,0.05]];
var V={},pidEl=document.getElementById('pid'),sendT=null;
P.forEach(function(p){
  var row=document.createElement('div');row.className='row';
  row.innerHTML='<b>'+p[1]+'</b><button>−</button><input type="range" min="'+p[2]+'" max="'+p[3]+'" step="'+p[4]+'"><button>+</button><span></span>';
  var b=row.querySelectorAll('button'),rg=row.querySelector('input'),sp=row.querySelector('span');
  V[p[0]]={rg:rg,sp:sp,step:p[4],min:p[2],max:p[3]};
  function set(v,send){v=Math.max(p[2],Math.min(p[3],v));v=Math.round(v/p[4])*p[4];
    rg.value=v;sp.textContent=v.toFixed(p[4]<0.01?3:2);if(send)queue();}
  V[p[0]].set=set;
  rg.addEventListener('input',function(){set(parseFloat(rg.value),true);});
  b[0].addEventListener('pointerdown',function(e){set(parseFloat(rg.value)-p[4],true);e.preventDefault();});
  b[1].addEventListener('pointerdown',function(e){set(parseFloat(rg.value)+p[4],true);e.preventDefault();});
  pidEl.appendChild(row);
});
function queue(){clearTimeout(sendT);sendT=setTimeout(function(){
  if(ws&&ws.readyState==1)ws.send('K,'+P.map(function(p){return V[p[0]].rg.value;}).join(','));},150);}
var msgEl=document.getElementById('msg');
document.getElementById('calbtn').addEventListener('pointerdown',function(e){
  if(ws&&ws.readyState==1){ws.send('CAL');msgEl.textContent='калибровка… не трогай дрон';}
  e.preventDefault();});
document.getElementById('pidbtn').addEventListener('pointerdown',function(e){
  pidEl.style.display=pidEl.style.display=='block'?'none':'block';e.preventDefault();});
var oldMsg=null;
function hookMsg(){var f=ws.onmessage;ws.onmessage=function(e){
  var a=e.data.split(',');
  if(a[0]=='G'){P.forEach(function(p,i){V[p[0]].set(parseFloat(a[i+1]),false);});return;}
  if(a[0]=='M'){msgEl.textContent=a.slice(1).join(',');return;}
  f(e);};}
var oldConn=conn;conn=function(){oldConn();hookMsg();};
hookMsg();
</script></body></html>"""
PAGE_B = PAGE.encode()
PAGE = None

# ========= Wi-Fi сеть дрона + веб-сервер =========
ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(essid=WIFI_NAME, password=WIFI_PASS, channel=6)
try:
    ap.config(txpower=6)        # меньше всплесков тока; в комнате хватает
except Exception:
    pass
ap.ifconfig(("192.168.43.42", "255.255.255.0", "192.168.43.42", "8.8.8.8"))

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", 80))
srv.listen(3)
srv.setblocking(False)
print("Wi-Fi:", WIFI_NAME, "| пульт: открой в Safari http://192.168.43.42")

EAGAIN = 11
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
pending = []            # [сокет, накопленный запрос, время] — ещё не поняли, чего хотят
ws = None               # открытый пульт
ws_buf = b""

def close_ws():
    global ws, ws_buf
    if ws:
        try:
            ws.close()
        except Exception:
            pass
    ws = None
    ws_buf = b""

def ws_send(data, op=1):
    if not ws:
        return
    if isinstance(data, str):
        data = data.encode()
    try:
        ws.send(bytes([0x80 | op, len(data)]) + data)   # сообщения короче 126 байт
    except OSError as e:
        if e.args[0] != EAGAIN:
            close_ws()

def send_gains():
    ws_send("G,%s,%s,%s,%s,%s" % (Kp, Ki, Kd, Kob, ACC_TAU))

def handle_http(c, req):
    global ws, ws_buf
    low = req.lower()
    if "upgrade: websocket" in low:
        key = ""
        for line in req.split("\r\n"):
            if line.lower().startswith("sec-websocket-key:"):
                key = line.split(":", 1)[1].strip()
        acc = binascii.b2a_base64(hashlib.sha1((key + WS_GUID).encode()).digest()).strip()
        resp = (b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                b"Connection: Upgrade\r\nSec-WebSocket-Accept: " + acc + b"\r\n\r\n")
        c.setblocking(True)
        c.send(resp)
        c.setblocking(False)
        close_ws()                  # пульт может быть только один — новый заменяет старый
        ws = c
        ws_buf = b""
        print("Пульт подключился")
        send_gains()
    else:
        try:
            c.setblocking(True)
            c.settimeout(2)
            c.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                    b"Content-Length: " + str(len(PAGE_B)).encode() + b"\r\nConnection: close\r\n\r\n")
            c.write(PAGE_B)
        except OSError:
            pass
        c.close()

def net_poll():
    """Не ждёт. Возвращает список текстовых команд с пульта."""
    global ws_buf
    msgs = []
    # новые подключения
    try:
        c, a = srv.accept()
        c.setblocking(False)
        pending.append([c, b"", time.ticks_ms()])
    except OSError:
        pass
    # запросы, которые ещё читаем
    for p in pending[:]:
        c = p[0]
        done = False
        try:
            d = c.recv(512)
            if not d:
                done = True
                c.close()
            else:
                p[1] += d
        except OSError as e:
            if e.args[0] != EAGAIN:
                done = True
                c.close()
        if not done and b"\r\n\r\n" in p[1]:
            done = True
            handle_http(c, p[1].decode())
        if not done and time.ticks_diff(time.ticks_ms(), p[2]) > 3000:
            done = True
            c.close()
        if done:
            pending.remove(p)
    # сообщения пульта
    if ws:
        try:
            d = ws.recv(256)
            if not d:
                close_ws()
            else:
                ws_buf += d
        except OSError as e:
            if e.args[0] != EAGAIN:
                close_ws()
        while ws and len(ws_buf) >= 2:
            b0, b1 = ws_buf[0], ws_buf[1]
            op = b0 & 0x0F
            ln = b1 & 0x7F
            i = 2
            if ln == 126:
                if len(ws_buf) < 4:
                    break
                ln = (ws_buf[2] << 8) | ws_buf[3]
                i = 4
            elif ln == 127:
                close_ws()
                break
            masked = b1 & 0x80
            need = i + (4 if masked else 0) + ln
            if len(ws_buf) < need:
                break
            if masked:
                mask = ws_buf[i:i + 4]
                i += 4
                payload = bytes([ws_buf[i + k] ^ mask[k & 3] for k in range(ln)])
            else:
                payload = ws_buf[i:i + ln]
            ws_buf = ws_buf[need:]
            if op == 1:
                msgs.append(payload.decode())
            elif op == 8:
                close_ws()
            elif op == 9:
                ws_send(payload, 0xA)
    return msgs

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

# ========= Датчик =========
i2c = I2C(0, sda=Pin(9), scl=Pin(8), freq=400000)
found = i2c.scan()
print(found)                               # ждём [104]
if MPU not in found:
    blink_forever(0.1)
i2c.writeto_mem(MPU, 0x6B, b'\x00')        # разбудить датчик
i2c.writeto_mem(MPU, 0x1A, b'\x04')        # встроенный фильтр ~21 Гц
time.sleep(2)

def read_gyro():
    data = i2c.readfrom_mem(MPU, 0x43, 6)  # gx, gy, gz
    gx, gy, gz = struct.unpack('>hhh', data)
    gx, gy, gz = gx / 131, gy / 131, gz/131          # °/с
    data = i2c.readfrom_mem(MPU, 0x3B, 6)  # ax, ay, az
    ax, ay, az = struct.unpack('>hhh', data)
    ax_v = ax / 16384
    ay_v = ay / 16384
    az_v = az / 16384
    if SWAP_XY:
        gx, gy = gy, gx
    return SIGN_X * gx, SIGN_Y * gy, gz, ax_v, ay_v, az_v

# ========= Калибровка =========
# При включении НЕ калибруемся. Берём сохранённое (calib.txt) или эти числа.
# Новая калибровка — кнопка КАЛИБР на телефоне: дрон на ровной поверхности, моторы стоят.
mpu_error_x = -1.6462914
mpu_error_y = 1.4754375
roll_error = 0.7521461
pitch_error = 3.1156078
yaw_error = -1.5268962
try:
    with open(CAL_FILE) as f:
        mpu_error_x, mpu_error_y, roll_error, pitch_error, yaw_error = [float(v) for v in f.read().split(",")]
    print("Калибровка из", CAL_FILE)
except (OSError, ValueError):
    print("Файла калибровки нет — беру числа из кода")

print("mpu_error_x:", mpu_error_x, " mpu_error_y:", mpu_error_y)
print("pitch_error:", pitch_error, " roll_error:", roll_error, "yaw error", yaw_error)

# ========= Миксер =========
# px > 0 → передние (M1, M2) сильнее;  py > 0 → левые (M2, M3) сильнее
def mix(px, py, yaw, yaw_i):
    yw = yaw*Kyaw + yaw_i                       # P + I по yaw, знаки по диагоналям
    m1 = (throttle_tohold + px - py) + yw   # правый перед
    m2 = (throttle_tohold + px + py) - yw   # левый перед
    m3 = (throttle_tohold - px + py) + yw   # левый зад
    m4 = (throttle_tohold - px - py) - yw   # правый зад
    return [max(0, min(MAX_PCT, round(v, 1))) for v in (m1, m2, m3, m4)]

def calc_L():
    return Kopilka_blocker / Ki if Ki > 0 else 0

def show():
    print(f"газ={throttle_tohold} Kp={Kp} Ki={Ki} Kd={Kd} Kob={Kob(throttle_tohold)} tau={ACC_TAU}")

# ========= Команды из терминала (провод) =========
cmd_buf = ""

def handle_command(line):
    global Kp, Ki, Kd, ACC_TAU, L, kopilka_x, kopilka_y
    line = line.strip().lower().replace(",", ".")
    parts = line.split()
    try:
        if line == "?":
            pass
        elif parts[0] == "kp":
            Kp = float(parts[1])
        elif parts[0] == "ki":
            Ki = float(parts[1])
            L = calc_L()
            kopilka_x = 0
            kopilka_y = 0
        elif parts[0] == "kd":
            Kd = float(parts[1])
        elif parts[0] == "tau":
            ACC_TAU = max(0.05, float(parts[1]))
        else:
            print("не понял:", line)
        show()
    except (ValueError, IndexError):
        print("не понял:", line)

led.value(1)                               # калибровка закончилась → погас

# ========= Основной цикл =========
L = calc_L()
angle_x = 0
angle_y = 0
kopilka_x = 0
kopilka_y = 0
kopilka_yaw = 0
L_YAW = YAW_I_MAX / Kyaw_i if Kyaw_i > 0 else 0
past = time.ticks_us()
n = 0
error = None
out = [0, 0, 0, 0]

phone = False           # пульт шлёт команды
phone_armed = False     # газ отдаём только после того, как на пульте был газ 0
last_cmd = time.ticks_ms()
t_tel = time.ticks_ms()
target_pitch = 0
target_roll = 0
target_yaw = 0          # желаемая скорость поворота, °/с
cal_left = 0            # >0 — идёт калибровка, столько замеров осталось
cal_s = [0.0] * 8       # суммы: gx, gy, gz, roll, pitch, gx², gy², gz²

print("Телефон: Wi-Fi " + WIFI_NAME + ", Safari → http://192.168.43.42 . Без пульта моторы не включатся.")
print("пробел = стоп | команда + Enter: kp 0.3, ki 0, kd 0.05, tau 0.5, ?")
show()

try:
    while True:
        present = time.ticks_us()
        dt = time.ticks_diff(present, past) / 1_000_000
        past = present
        # --- клавиатура (если подключён провод) ---
        while poll.poll(0):
            ch = sys.stdin.read(1)
            if cmd_buf == "" and ch == " ":
                throttle_tohold = 0
                phone_armed = False
                print("СТОП: газ = 0")
            elif ch in "\r\n":
                if cmd_buf.strip():
                    handle_command(cmd_buf)
                cmd_buf = ""
            elif ch != "\x1b":
                cmd_buf += ch

        # --- пульт в телефоне ---
        for msg in net_poll():
            if msg == "S":
                throttle_tohold = 0
                phone_armed = False
                target_pitch = 0
                target_roll = 0
                target_yaw = 0
                print("СТОП с телефона")
                continue
            if msg == "CAL":
                if phone_armed and throttle_tohold > 0:
                    ws_send("M,сначала газ 0")
                else:
                    phone_armed = False             # после калибровки снова опусти газ в 0
                    throttle_tohold = 0
                    cal_left = CAL_SAMPLES
                    cal_s = [0.0] * 8
                    print("Калибровка с телефона, не трогай дрон...")
                continue
            p = msg.split(",")
            if p[0] == "K" and len(p) == 6:          # новые PID с телефона
                try:
                    new_ki = float(p[2])
                    Kp = float(p[1])
                    Kd = float(p[3])
                    #Kob = float(p[4])
                    ACC_TAU = max(0.05, float(p[5]))
                    if new_ki != Ki:
                        Ki = new_ki
                        L = calc_L()
                        kopilka_x = 0
                        kopilka_y = 0
                    show()
                except ValueError:
                    pass
                continue
            if p[0] != "C" or len(p) not in (4, 5):
                continue
            try:
                thr = clamp(float(p[1]), 0, 1) * MAX_PCT
                r = clamp(float(p[2]), -1, 1)
                pt = clamp(float(p[3]), -1, 1)
                yw = clamp(float(p[4]), -1, 1) if len(p) == 5 else 0
            except ValueError:
                continue
            last_cmd = time.ticks_ms()
            if not phone:
                phone = True
                phone_armed = False
                print("Пульт шлёт команды — опусти газ в 0")
            if not phone_armed and thr < 2:
                phone_armed = True
                print("Газ твой")
            if phone_armed:
                throttle_tohold = round(thr, 1)
                target_pitch = STICK_PITCH_SIGN * pt * MAX_TILT
                target_roll = STICK_ROLL_SIGN * r * MAX_TILT
                target_yaw = STICK_YAW_SIGN * yw * MAX_YAW_RATE

        # --- нет связи → стоп ---
        if phone and time.ticks_diff(time.ticks_ms(), last_cmd) > LINK_TIMEOUT_MS:
            phone = False
            phone_armed = False
            throttle_tohold = 0
            target_pitch = 0
            target_roll = 0
            target_yaw = 0
            print("СВЯЗЬ ПОТЕРЯНА — газ 0")

        # --- гироскоп + акселерометр ---
        gx, gy, gz, ax_v, ay_v, az_v = read_gyro()
        if cal_left > 0:                            # идёт калибровка с телефона
            cal_s[0] += gx; cal_s[1] += gy; cal_s[2] += gz
            cal_s[3] += math.atan2(ay_v, az_v) * -57.3
            cal_s[4] += math.atan2(ax_v, az_v) * 57.3
            cal_s[5] += gx * gx; cal_s[6] += gy * gy; cal_s[7] += gz * gz
            cal_left -= 1
            if cal_left == 0:
                N = CAL_SAMPLES
                mx, my, mz = cal_s[0] / N, cal_s[1] / N, cal_s[2] / N
                std = max(math.sqrt(max(0, cal_s[5] / N - mx * mx)),
                          math.sqrt(max(0, cal_s[6] / N - my * my)),
                          math.sqrt(max(0, cal_s[7] / N - mz * mz)))
                if std > CAL_MAX_STD:
                    print("Калибровка НЕ принята: дрон двигался, разброс", std)
                    ws_send("M,двигался (%.1f) — повтори" % std)
                else:
                    mpu_error_x, mpu_error_y, yaw_error = mx, my, mz
                    roll_error, pitch_error = cal_s[3] / N, cal_s[4] / N
                    angle_x = 0
                    angle_y = 0
                    try:
                        with open(CAL_FILE, "w") as f:
                            f.write("%f,%f,%f,%f,%f" % (mpu_error_x, mpu_error_y, roll_error, pitch_error, yaw_error))
                    except OSError:
                        pass
                    print("Калибровка готова:", mpu_error_x, mpu_error_y, yaw_error, "| roll", roll_error, "pitch", pitch_error)
                    ws_send("M,OK p%.2f r%.2f gz%.2f" % (pitch_error, roll_error, yaw_error))
        rate_x = gx - mpu_error_x
        rate_y = gy - mpu_error_y
        angle_x += rate_x * dt
        angle_y += rate_y * dt
        roll_angle = math.atan2(ay_v, az_v) * -57.3 - roll_error
        pitch_angle = math.atan2(ax_v, az_v) * 57.3 - pitch_error
        yaw_angle = target_yaw - (gz - yaw_error)   # ошибка скорости поворота: хочу − есть
        
        acc_share = min(dt / ACC_TAU, 0.2)
        angle_x = angle_x * (1 - acc_share) + pitch_angle * acc_share
        angle_y = angle_y * (1 - acc_share) + roll_angle * acc_share

        # --- защита: перевернулся → отбираем газ ---
        if phone_armed and (abs(angle_x) > STOP_ANGLE or abs(angle_y) > STOP_ANGLE):
            phone_armed = False
            throttle_tohold = 0
            print("Слишком большой наклон — стоп. Опусти газ в 0")

        # --- PID: ошибка = где я сейчас − где хочу быть ---
        error_x = angle_x - target_pitch
        error_y = angle_y - target_roll
        if throttle_tohold < I_MIN_THROTTLE:
            kopilka_x = 0
            kopilka_y = 0
            kopilka_yaw= 0
        else:
            kopilka_x = max(-L, min(L, kopilka_x + error_x * dt))
            kopilka_y = max(-L, min(L, kopilka_y + error_y * dt))
            kopilka_yaw = max(-L_YAW, min(L_YAW, kopilka_yaw + yaw_angle * dt))
            
        p_x = Kob(throttle_tohold)*(Kp * error_x)
        p_y = Kob(throttle_tohold)*(Kp * error_y)
        i_x = Ki * kopilka_x
        i_y = Ki * kopilka_y
        d_x = Kob(throttle_tohold)*(Kd * rate_x)
        d_y = Kob(throttle_tohold)*(Kd * rate_y)
        yaw_i = Kyaw_i*kopilka_yaw
        out = mix(p_x + i_x + d_x, p_y + i_y + d_y, yaw_angle, yaw_i)
        
        # моторы крутятся ТОЛЬКО когда пульт подключён, готов и газ > 0
        if MOTORS_ON and phone_armed and throttle_tohold > 0 and cal_left == 0:
            for m, pc in zip(motors, out):
                m.duty_u16(int(pc / 100 * 65535))
        else:
            stop_all()
            out = [0, 0, 0, 0]
            kopilka_x = 0
            kopilka_y = 0
            kopilka_yaw = 0

        # --- светодиод: горит = газ твой | часто = пульт есть, опусти газ | медленно = ждём пульт ---
        ms = time.ticks_ms()
        if phone_armed:
            led.value(0)
        elif phone:
            led.value((ms // 100) % 2)
        else:
            led.value((ms // 500) % 2)

        # --- телеметрия на телефон 10 раз в секунду ---
        if ws and time.ticks_diff(ms, t_tel) > 100:
            t_tel = ms
            state = "tel" if phone_armed else "wait"
            ws_send("T,%.1f,%.1f,%s,%s,%s,%s,%s,%s" % (angle_x, angle_y, throttle_tohold, state,
                                                       out[0], out[1], out[2], out[3]))

        n += 1
        if n % PRINT_EVERY == 0 and cmd_buf == "":
            print(f"x {angle_x:5.1f} y {angle_y:5.1f}, yaw{yaw_angle} | I {i_x:5.1f} {i_y:5.1f} Iyaw {yaw_i:5.1f} | dt {dt*1000:4.1f}мс | M {out[0]} {out[1]} {out[2]} {out[3]} | g {throttle_tohold} | цель {target_pitch:4.1f} {target_roll:4.1f} | {'тел' if phone_armed else ('ждёт газ 0' if phone else 'нет пульта')}")
except Exception as e:
    error = e
finally:
    stop_all()
    for m in motors:
        m.deinit()
    for g in PINS:
        Pin(g, Pin.OUT, value=0)
    try:
        close_ws()
        srv.close()
    except Exception:
        pass
    print("Моторы выключены")

if error:
    print("Ошибка:", error)
    blink_forever(0.5)