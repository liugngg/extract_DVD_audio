import ttkbootstrap as ttk
from tkinter import filedialog, messagebox, scrolledtext
import subprocess
import json
import threading
import os
import re

class AudioExtractorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("蓝光/DVD ISO 音频提取工具 -liug")
        self.root.geometry("900x650")
        
        # 设置主题
        self.style = ttk.Style(theme="superhero")

        # 媒体文件类型
        self.video_exts = ('.mp4', '.mkv', '.avi', '.mpeg', '.mpg', '.wmv')
        self.audio_exts = ('.mp3', '.aac', '.mka', '.mpa', '.flac', '.wav', '.wma', '.ogg', '.ape')
        
        # 变量
        self.iso_path = ttk.StringVar()
        self.output_dir = ttk.StringVar(value=os.path.expanduser("~\\Desktop"))
        self.audio_streams = [] # 存储探测到的音频流信息
        self.selected_stream_index = ttk.IntVar()
        self.audio_bitrate = ttk.StringVar(value="256k")
        self.is_processing = False
        
        self.create_widgets()
        
    def create_widgets(self):
        # --- 布局容器 ---
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 1. 文件选择区域
        lf_input = ttk.LabelFrame(main_frame, text="输入源", padding=10)
        lf_input.pack(fill=tk.X, pady=5)
        
        ttk.Entry(lf_input, textvariable=self.iso_path, width=60).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(lf_input, text="浏览 ISO 文件", command=self.browse_iso, width=12).pack(side=tk.LEFT, padx=5)

        # 2. 设置区域
        lf_settings = ttk.LabelFrame(main_frame, text="提取设置", padding=10)
        lf_settings.pack(fill=tk.X, pady=5)
        
        # 音轨选择
        ttk.Label(lf_settings, text="选择音轨:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.stream_combo = ttk.Combobox(lf_settings, state="readonly", width=65) 
        self.stream_combo.grid(row=0, column=1, columnspan=2, sticky=tk.EW, padx=5, pady=5)
        self.stream_combo.bind("<<ComboboxSelected>>", self.on_stream_select)
        ttk.Button(lf_settings, text="分析音轨", command=self.analyze_iso, bootstyle="info-outline", width=12).grid(row=0, column=3, padx=5)
        
        # 比特率选择
        ttk.Label(lf_settings, text="AAC 比特率:").grid(row=1, column=0, sticky=tk.W, padx=5)
        bitrate_frame = ttk.Frame(lf_settings)
        bitrate_frame.grid(row=1, column=1, sticky=tk.W)
        modes = ["64k", "128k", "192k", "256k", "320k", "512k"]
        for i, mode in enumerate(modes):
            ttk.Radiobutton(bitrate_frame, text=mode, variable=self.audio_bitrate, value=mode).pack(side=tk.LEFT, padx=5)
            
        # 输出目录
        ttk.Label(lf_settings, text="保存位置:").grid(row=2, column=0, sticky=tk.W, padx=5)
        ttk.Entry(lf_settings, textvariable=self.output_dir).grid(row=2, column=1, sticky=tk.EW, padx=5, pady=5)
        ttk.Button(lf_settings, text="选择保存路径", command=self.browse_output, width=12,
                bootstyle="warning-outline").grid(row=2, column=2, padx=5)
        ttk.Button(lf_settings, text="打开输出目录", command=self.open_output, width=12, 
                bootstyle="info").grid(row=2, column=3, padx=5)

        lf_settings.columnconfigure(1, weight=1)

        # 3. 执行区域
        lf_action = ttk.Frame(main_frame)
        lf_action.pack(fill=tk.X, pady=10)
        
        self.btn_extract = ttk.Button(lf_action, text="提取音频并转换为 AAC", command=self.start_extraction, bootstyle="success", width=30)
        self.btn_extract.pack()

        # 4. 日志与进度
        ttk.Label(main_frame, text="处理日志:").pack(anchor=tk.W)
        self.log_text = scrolledtext.ScrolledText(main_frame, height=12, state='disabled', font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=5)

    def log(self, message):
        """向日志窗口添加信息"""
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')
        self.root.update_idletasks()

    def browse_iso(self):
        filename = filedialog.askopenfilename(filetypes=[("ISO Files", "*.iso"), ("视频文件", self.video_exts),
                                            ("音频文件", self.audio_exts), ("All Files", "*.*")])
        if filename:
            self.iso_path.set(filename)
            self.audio_streams = []
            self.stream_combo['values'] = []
            self.stream_combo.set('')

    def browse_output(self):
        dirname = filedialog.askdirectory()
        if dirname:
            self.output_dir.set(dirname)

    def open_output(self):
        """打开输出目录"""
        if self.output_dir.get():
            os.startfile(self.output_dir.get())

    def check_ffmpeg(self):
        """检查 FFmpeg 是否可用"""
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def format_duration(self, seconds):
        """将秒数格式化为 HH:MM:SS"""
        try:
            if not seconds:
                return "未知时长"
            secs = float(seconds)
            if secs < 1.0: 
                return "未知时长"
            
            hours = int(secs // 3600)
            minutes = int((secs % 3600) // 60)
            seconds_int = int(secs % 60)
            return f"{hours:02d}:{minutes:02d}:{seconds_int:02d}"
        except (ValueError, TypeError):
            return "未知时长"

    def analyze_iso(self):
        if not self.iso_path.get():
            messagebox.showwarning("提示", "请先选择 ISO 文件")
            return
            
        if not os.path.exists(self.iso_path.get()):
            messagebox.showerror("错误", "文件不存在")
            return

        self.log("正在分析 ISO 文件，请稍候...")
        self.root.update_idletasks()
        
        cmd = [
            "ffprobe", "-v", "quiet", "-print_format", "json", 
            "-show_streams", self.iso_path.get()
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8')
            data = json.loads(result.stdout)
            
            self.audio_streams = []
            display_list = []
            
            streams = data.get('streams', [])
            
            for idx, stream in enumerate(streams):
                if stream.get('codec_type') == 'audio':
                    codec_name = stream.get('codec_name', 'unknown').upper()
                    channels = stream.get('channels', '?')
                    lang = stream.get('tags', {}).get('language', 'und').upper()
                    title = stream.get('tags', {}).get('title', '')
                    
                    duration_sec = stream.get('duration')
                    duration_text = self.format_duration(duration_sec)
                    
                    # 在显示文本中增加全局 ID 方便调试（可选）
                    stream_idx = stream.get('index', '?')
                    
                    info_text = f"ID:{stream_idx} | {codec_name} | {channels}Ch | 语言:{lang} | 时长:{duration_text}"
                    if title:
                        info_text += f" | {title}"
                    
                    self.audio_streams.append(stream)
                    display_list.append(info_text)
            
            if not display_list:
                self.log("未在 ISO 中找到音频流。")
                messagebox.showinfo("结果", "未找到音频流")
            else:
                self.stream_combo['values'] = display_list
                self.stream_combo.current(0)
                self.on_stream_select(None) 
                self.log(f"分析完成，共发现 {len(display_list)} 个音频流。")
                
        except subprocess.CalledProcessError as e:
            self.log(f"分析失败: {e.stderr}")
            messagebox.showerror("错误", "无法分析文件，请确保 FFmpeg 已安装。")
        except Exception as e:
            self.log(f"发生错误: {str(e)}")

    def on_stream_select(self, event):
        pass

    def start_extraction(self):
        if not self.audio_streams:
            messagebox.showwarning("提示", "请先分析 ISO 并选择音轨")
            return
            
        if self.is_processing:
            return

        selected_idx = self.stream_combo.current()
        if selected_idx == -1:
            return

        thread = threading.Thread(target=self.run_extraction, args=(selected_idx,))
        thread.daemon = True
        thread.start()

    def run_extraction(self, selected_idx):
        self.is_processing = True
        self.btn_extract.config(state="disabled")
        self.progress.start(10)
        self.log("开始提取任务...")
        
        try:
            iso_file = self.iso_path.get()
            stream_data = self.audio_streams[selected_idx]
            
            # --- 修复点开始 ---
            # 获取该流在 ISO 中的全局索引
            # 错误做法: -map 0:a:{index} (把全局索引当成了音频相对索引)
            # 正确做法: -map 0:{index}  (直接指定该流)
            global_stream_index = stream_data.get('index')
            # --- 修复点结束 ---
            
            # 构建输出文件名
            lang = stream_data.get('tags', {}).get('language')
            if lang:
                lang_suffix = f"_{lang}"
            else:
                lang_suffix = ""
                
            base_name = os.path.splitext(os.path.basename(iso_file))[0]
            out_filename = f"{base_name}{lang_suffix}.aac"
            out_path = os.path.join(self.output_dir.get(), out_filename)
            
            # FFmpeg 命令
            cmd = [
                "ffmpeg", "-i", iso_file,
                # 使用 0:{全局索引} 映射
                "-map", f"0:{global_stream_index}",
                "-c:a", "aac",
                "-b:a", self.audio_bitrate.get(),
                "-y",
                out_path
            ]
            
            self.log(f"正在提取流 ID: {global_stream_index} ...")
            # self.log(f"执行命令: {' '.join(cmd)}") # 调试用，实际跑注释掉防止日志过长
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='ignore')
            
            for line in process.stdout:
                if "Duration" in line and "start" in line:
                    self.log(f"Input info: {line.strip()}")
            
            process.wait()
            
            if process.returncode == 0:
                self.log(f"成功！文件已保存至: {out_path}")
                messagebox.showinfo("完成", "提取完成！")
            else:
                self.log(f"出错，FFmpeg 返回码: {process.returncode}")
                
        except Exception as e:
            self.log(f"提取过程中发生异常: {str(e)}")
            messagebox.showerror("错误", str(e))
        finally:
            self.is_processing = False
            self.progress.stop()
            self.btn_extract.config(state="normal")

# 避免报错
import tkinter as tk

if __name__ == "__main__":
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True)
    except FileNotFoundError:
        print("错误: 未找到 FFmpeg。请确保已安装并添加到环境变量 Path 中。")
            
    root = tk.Tk()
    app = AudioExtractorApp(root)
    root.mainloop()
