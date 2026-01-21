# 蓝光DVD/多媒体 文件音频提取转换工具

## 1.主要功能：

1. 从蓝光DVD/多媒体文件中提取音频并以AAC格式保存。

## 2. 打包命令

- 生成单文件格式（pyinstaller）
  `pyinstaller -i liug.ico -F -w extract_audio.py --clean -n DVD音频提取工具` 

- 生成单文件格式（Nuitka --onefile自动压缩）
  
  `python -m nuitka --mingw64 --onefile --lto=yes --show-progress --output-dir=dist --remove-output --plugin-enable=tk-inter --windows-console-mode=disable --windows-icon-from-ico=liug.ico extract_audio.py`

- 生成单文件格式（Nuitka --使用upx 压缩）
  
  `python -m nuitka --mingw64 --onefile --onefile-no-compression --plugin-enable=upx --lto=yes --show-progress --output-dir=dist --remove-output --plugin-enable=tk-inter --windows-console-mode=disable --windows-icon-from-ico=liug.ico extract_audio.py

## 3. 作者

- [liugngg (GitHub地址)](https://github.com/liugngg)
