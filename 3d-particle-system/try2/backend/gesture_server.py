import cv2
import mediapipe as mp
import numpy as np
from flask import Flask, render_template, Response, jsonify
from flask_cors import CORS
import json
import threading
import time

app = Flask(__name__)
CORS(app)  # 启用CORS支持

# MediaPipe初始化
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# 全局变量存储手势数据
gesture_data = {
    'hand_openness': 0.0,  # 手掌张开程度 (0-1)
    'hand_detected': False,
    'gesture_type': 'none'  # 'open', 'closed', 'none'
}

# 摄像头处理线程
camera_thread = None
camera_running = False

# 启动摄像头处理线程
def start_camera_processing():
    global camera_running, gesture_data
    
    cap = cv2.VideoCapture(0)
    
    # 设置摄像头参数
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    camera_running = True
    
    while camera_running:
        success, frame = cap.read()
        if not success:
            break
        
        # 处理手势识别
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)
        
        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0]
            
            # 计算手掌张开程度
            openness = calculate_hand_openness(landmarks)
            
            # 更新手势数据
            gesture_data['hand_openness'] = openness
            gesture_data['hand_detected'] = True
            
            # 判断手势类型
            if openness > 0.6:
                gesture_data['gesture_type'] = 'open'
            elif openness < 0.4:
                gesture_data['gesture_type'] = 'closed'
            else:
                gesture_data['gesture_type'] = 'transition'
        else:
            # 没有检测到手
            gesture_data['hand_detected'] = False
            gesture_data['gesture_type'] = 'none'
            gesture_data['hand_openness'] = 0.0
        
        # 降低处理频率，减少CPU占用
        time.sleep(0.05)  # 每秒处理20帧
    
    cap.release()

def stop_camera_processing():
    global camera_running
    camera_running = False

def calculate_hand_openness(landmarks):
    """计算手掌张开程度"""
    if not landmarks:
        return 0.0
    
    # 手腕点
    wrist = landmarks.landmark[0]
    
    # 指尖点索引
    tips = [8, 12, 16, 20]  # 食指、中指、无名指、小指尖端
    
    total_dist = 0.0
    
    # 计算指尖到手腕的距离
    for tip_idx in tips:
        tip = landmarks.landmark[tip_idx]
        dist = np.sqrt((tip.x - wrist.x)**2 + (tip.y - wrist.y)**2)
        total_dist += dist
    
    # 平均距离
    avg_dist = total_dist / len(tips)
    
    # 归一化到0-1范围
    # 经验值：张开手平均距离约0.3-0.4，握拳约0.1-0.15
    openness = (avg_dist - 0.1) * 3.33  # 映射到0-1范围
    return max(0.0, min(1.0, openness))

def process_gesture_frame(frame):
    """处理手势识别帧"""
    global gesture_data
    
    # 转换BGR到RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # 处理手势
    results = hands.process(rgb_frame)
    
    if results.multi_hand_landmarks:
        landmarks = results.multi_hand_landmarks[0]
        
        # 计算手掌张开程度
        openness = calculate_hand_openness(landmarks)
        
        # 更新手势数据
        gesture_data['hand_openness'] = openness
        gesture_data['hand_detected'] = True
        
        # 判断手势类型
        if openness > 0.6:
            gesture_data['gesture_type'] = 'open'
        elif openness < 0.4:
            gesture_data['gesture_type'] = 'closed'
        else:
            gesture_data['gesture_type'] = 'transition'
            
        # 绘制手势标记（可选，用于调试）
        mp_drawing.draw_landmarks(frame, landmarks, mp_hands.HAND_CONNECTIONS)
        
        # 在图像上显示手势信息
        cv2.putText(frame, f'Openness: {openness:.2f}', (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f'Gesture: {gesture_data["gesture_type"]}', (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    else:
        # 没有检测到手
        gesture_data['hand_detected'] = False
        gesture_data['gesture_type'] = 'none'
        gesture_data['hand_openness'] = 0.0
    
    return frame

def generate_frames():
    """生成视频流帧"""
    cap = cv2.VideoCapture(0)
    
    # 设置摄像头参数
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        # 处理手势识别
        processed_frame = process_gesture_frame(frame)
        
        # 编码为JPEG格式
        ret, buffer = cv2.imencode('.jpg', processed_frame)
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    cap.release()

@app.route('/')
def index():
    """主页面"""
    return "Gesture Recognition Server is running!"

@app.route('/video_feed')
def video_feed():
    """视频流端点"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/gesture_data')
def get_gesture_data():
    """获取手势数据API"""
    return jsonify(gesture_data)

@app.route('/health')
def health_check():
    """健康检查"""
    return jsonify({'status': 'healthy', 'timestamp': time.time()})

if __name__ == '__main__':
    print("启动手势识别服务器...")
    print("访问 http://localhost:5000 查看服务器状态")
    print("手势数据API: http://localhost:5000/gesture_data")
    print("视频流: http://localhost:5000/video_feed")
    
    # 启动摄像头处理线程
    import threading
    camera_thread = threading.Thread(target=start_camera_processing)
    camera_thread.daemon = True
    camera_thread.start()
    print("摄像头处理线程已启动...")
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)