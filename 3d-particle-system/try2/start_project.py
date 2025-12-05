import subprocess
import sys
import os

def start_project():
    try:
        # 获取当前脚本所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        print("正在启动3D粒子系统...")
        print("================================")
        
        # 启动前端HTTP服务器（端口8000）
        frontend_cmd = [sys.executable, "-m", "http.server", "8000"]
        frontend_process = subprocess.Popen(
            frontend_cmd,
            cwd=current_dir,
            shell=True
        )
        print("✅ 前端HTTP服务器已启动: http://localhost:8000")
        
        # 启动后端手势识别服务（端口5000）
        backend_dir = os.path.join(current_dir, "backend")
        backend_cmd = [sys.executable, "gesture_server.py"]
        backend_process = subprocess.Popen(
            backend_cmd,
            cwd=backend_dir,
            shell=True
        )
        print("✅ 后端手势识别服务已启动: http://localhost:5000")
        
        print("================================")
        print("项目启动完成！")
        print("前端地址: http://localhost:8000/test.html")
        print("按 Ctrl+C 停止所有服务")
        print("================================")
        
        # 等待用户中断
        while True:
            pass
            
    except KeyboardInterrupt:
        print("\n================================")
        print("正在停止所有服务...")
        
        # 停止后端服务
        backend_process.terminate()
        try:
            backend_process.wait(timeout=2)
            print("✅ 后端手势识别服务已停止")
        except subprocess.TimeoutExpired:
            backend_process.kill()
            print("⚠️  后端手势识别服务已强制停止")
        
        # 停止前端服务
        frontend_process.terminate()
        try:
            frontend_process.wait(timeout=2)
            print("✅ 前端HTTP服务器已停止")
        except subprocess.TimeoutExpired:
            frontend_process.kill()
            print("⚠️  前端HTTP服务器已强制停止")
        
        print("================================")
        print("所有服务已停止！")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    start_project()
