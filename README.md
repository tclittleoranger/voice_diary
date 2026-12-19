# 多功能日记本（MultiDiary）

一个在本机运行的 Windows 桌面日记应用：可以保存音频、照片、视频和文字，用日历按日期浏览，在应用内播放音频、查看照片和搜索文字内容。

所有日记和媒体文件都保存在本机，不依赖账号、服务器或网络服务。

## 功能

- 首页：写日记、查日记、设置。
- 写日记：
  - 选择日期，默认今天，不能保存未来日期。
  - 一次选择多个媒体文件：音频、照片、视频可以混合选择。
  - 支持的音频：`.mp3`、`.wav`、`.m4a`、`.aac`、`.flac`、`.ogg`、`.wma`。
  - 支持的照片：`.jpg`、`.jpeg`、`.png`、`.bmp`、`.gif`、`.webp`、`.tif`、`.tiff`。
  - 支持视频：`.mp4`、`.mov`、`.avi`、`.mkv`、`.webm`、`.wmv`、`.m4v`、`.mpg`、`.mpeg`、`.3gp`。
  - 媒体文件、转写文字、总结至少填写一项。
  - 媒体文件处理方式：复制（保留原文件）或移动（保存成功后删除原文件）。
  - 保存成功后清空媒体选择和文字，保留当前日期，方便继续写。
- 查日记：
  - 采用左右两栏：左侧是日历和录音播放器，右侧是当天全部日记内容，内容区域占据页面主要高度。
  - 用日历选择日期，显示当天全部记录，按创建时间从早到晚排列。
  - 每条记录显示创建时间、全部媒体文件、转写文字和总结。
  - 音频：可在左侧播放器播放、暂停、拖动进度、切换倍速；同一天有多条音频时用下拉框或“点击播放”选择。
  - 照片：显示缩略图，点击可放大查看，也可以调用系统程序打开。
  - 视频：显示首帧缩略图和时长，点击后使用 Windows 默认播放器打开。
  - 音频或视频文件缺失时，记录中会显示“文件不存在”。
- 搜索日记：
  - 在转写文字和总结中搜索关键字。
  - 搜索结果显示日期、匹配片段和该日记的入口。
  - 点击“查看这一天的日记”跳转到对应日期的查日记页。
  - 中文关键字和英文关键字都支持；英文不区分大小写。
- 设置：
  - 文件存储位置。
  - 默认媒体处理方式（复制 / 移动）。
  - 界面语言（简体中文 / English）。
  - 修改后自动保存，不显示单独的保存按钮。
- 单实例：重复启动时恢复并激活已有窗口，不再打开第二个主窗口。
- 所有页面共用暖纸色视觉系统，带页面滑动切换和右下角渐隐提示。

## 技术栈

- Python 3.10+（当前开发环境为 Python 3.13.15）
- GUI：`tkinter` / `ttk`
- 日历：`tkcalendar`（Babel 提供中文和英文日期数据）
- 数据库：Python 内置 `sqlite3`
- 音频和视频解码：`PyAV`（内置 FFmpeg 解码库）
- 音频输出：`sounddevice`（PortAudio）
- 数值处理：`numpy`
- 图片和缩略图：`Pillow`
- 不依赖 Electron、Web 前端或 Flask/Django

## 应用图标

![MultiDiary icon](assets/app.png)

图标使用暖纸色视觉系统的赤陶色背景，主体是一本打开的书和媒体播放徽章。书本图形来自 [Lucide](https://lucide.dev/) 的 `book-open` 图标（ISC License），经过重新配色和组合；授权说明见 [assets/ICON_LICENSE.txt](assets/ICON_LICENSE.txt)。

窗口标题栏和任务栏使用 `assets/app.ico`，打包后的 exe 也使用同一图标。

## 项目结构

```text
voice_diary/
├─ main.py                  # 程序入口：设置、单实例、数据库初始化、启动界面
├─ db.py                    # 数据层：entries/media 表、数据库迁移、搜索查询
├─ ui.py                    # 界面：首页、写日记、查日记、搜索、设置
├─ audio_player.py          # 音频解码、播放、暂停、定位、倍速
├─ media_service.py         # 媒体类型识别、复制、缩略图、视频时长、系统打开
├─ search.py                # 搜索片段生成
├─ settings.py              # 设置读写、数据目录迁移
├─ i18n.py                  # 简体中文 / English 文案
├─ single_instance.py       # Windows 单实例互斥量和窗口激活
├─ hooks/
│  └─ hook-babel.py         # 打包时只保留中文和英文需要的 Babel 数据
├─ assets/
│  ├─ app.ico               # Windows 应用图标
│  ├─ app.png               # 256px 图标预览
│  ├─ app-icon.svg          # 图标矢量源文件
│  └─ ICON_LICENSE.txt      # 图标授权说明
├─ requirements.txt
├─ README.md
├─ LICENSE
├─ .gitignore
├─ settings.json            # 运行后生成，不提交
└─ data/                    # 默认数据目录，不提交
   ├─ diary.db
   ├─ audio/
   ├─ images/
   └─ videos/
```

## 安装和运行

在项目根目录打开 PowerShell：

```powershell
python -m pip install -r requirements.txt
python main.py
```

`requirements.txt`：

```text
tkcalendar>=1.6.1
Pillow>=10.0
av>=19.1.0
numpy>=2.0
sounddevice>=0.5.6
```

也可以使用虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

首次运行时会自动创建 `data/`、`data/audio/`、`data/images/`、`data/videos/` 和 `diary.db`。

## 使用说明

### 写日记

1. 在首页点击“写日记 / 存日记”。
2. 选择日期，默认是今天，不能选择未来日期。
3. 点击“选择文件”，一次可以选择一个或多个音频、照片、视频。
4. 在列表中可以查看已经选择的文件；点击“清除选择”重新选择。
5. 选择“复制（保留原文件）”或“移动（保存成功后删除原文件）”。
6. 填写“转写文字”和“今日日记总结”中的任意一项或两项。
7. 点击“保存”。

规则：

- 媒体文件、转写文字、总结至少填写一项。
- 移动模式下，程序先把媒体复制到数据目录并写入数据库，成功后才删除原文件。
- 如果复制或数据库写入失败，本次已经复制的媒体文件会被清理，原文件不会被删除。
- 如果数据库保存成功但某个原文件删除失败，右下角会提示第一个删除失败的文件。
- 不支持的扩展名会被跳过并给出提示。

### 查日记和播放

- 页面左侧是日期和媒体控制区，右侧是当天全部日记内容。
- 选择日期后，当天所有日记会显示在右侧，占据主要高度。
- 音频会出现在左侧“录音回放”下拉框中，选择后点击“播放”；播放中按钮显示“暂停”。
- 进度条可以拖动定位，进度条下方显示“当前时间 / 总时长”。
- 播放按钮右侧的倍速按钮按 `1.0× → 1.25× → 1.5× → 2.0× → 1.0×` 循环切换。
- 倍速通过重采样实现，速度提高时音高也会同步升高。
- 每条音频记录中也有“点击播放”链接，可直接开始播放该录音。
- 照片显示缩略图，点击“点击查看照片”会打开应用内图片查看器。
- 视频显示首帧缩略图、时长和“点击用系统播放器打开”；视频不会在应用内播放。
- 切换日期、切换音频或离开查日记页时，当前播放会停止并释放设备。
- 如果音频文件中有个别损坏数据包，解码器会跳过坏包继续播放其余内容；整个文件无法解码时才显示错误提示。

### 搜索日记

1. 在查日记页右上角点击“搜索日记”。首页不再提供搜索入口。
2. 输入要查找的关键字，按 Enter 或点击“搜索”。
3. 结果会列出匹配的日期、匹配字段（转写文字或总结）和片段。
4. 点击“查看这一天的日记”进入对应日期的查日记页。

搜索范围是每条日记的转写文字和总结，不搜索媒体文件名。

### 设置

1. **文件存储位置**：显示当前 `diary.db` 和 `audio/`、`images/`、`videos/` 所在目录。更改后会复制现有数据，旧位置文件保留。
2. **默认文件处理方式**：复制或移动，决定每次打开写日记页时的默认选项。
3. **语言**：简体中文或 English，切换后立即生效。首次打开且没有历史设置时，优先使用系统界面语言；中文系统使用简体中文，其他系统使用 English。

设置页没有单独的保存按钮，修改后自动保存；结果通过右下角提示显示。

## 数据结构和自动迁移

旧版数据库中的 `entries.audio_path` 会在首次启动时自动迁移：

- `entries` 表保存日期、创建时间、转写文字和总结。
- `media` 表保存每条日记的媒体附件，一条日记可以关联多条记录。

```text
entries
  id, date, created_at, transcript, summary

media
  id, entry_id, kind, path, original_name, mime, size, created_at
```

`kind` 为 `audio`、`image` 或 `video`。数据库只保存相对路径，媒体文件本身放在数据目录中。

迁移在事务中执行，旧数据库结构会保留到迁移成功为止；原媒体文件不会被修改或删除。可以直接用旧版本的 `diary.db` 和 `data/` 目录启动新版本。

### 文件目录

- 音频：`data/audio/`
- 照片：`data/images/`
- 视频：`data/videos/`

文件名格式为：

```text
日期_时分秒_原文件名
```

如果同一秒出现同名文件，会自动追加序号。

### 设置文件

设置保存在应用目录的 `settings.json`：

- 源码运行：项目根目录。
- exe 运行：exe 所在目录。

旧设置中的 `default_audio_action` 会自动读取并转换为 `default_media_action`。

## 打包

PyInstaller 只在打包时使用，不是运行依赖：

```powershell
python -m pip install pyinstaller
```

### 文件夹版（onedir，推荐）

```powershell
python -m PyInstaller --noconfirm --clean --onedir --windowed --name MultiDiary --additional-hooks-dir hooks --collect-all tkcalendar --icon assets/app.ico --add-data "assets/app.ico;assets" --add-data "assets/app.png;assets" main.py
```

生成：

```text
dist\MultiDiary\MultiDiary.exe
dist\MultiDiary\_internal\...
```

使用和复制时需要保留整个 `MultiDiary` 文件夹。

### 单文件版（onefile）

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name MultiDiary --additional-hooks-dir hooks --collect-all tkcalendar --icon assets/app.ico --add-data "assets/app.ico;assets" --add-data "assets/app.png;assets" main.py
```

生成：

```text
dist\MultiDiary.exe
```

当前构建体积约：

- onedir 文件夹：约 152 MB
- onefile 单文件：约 60 MB

体积主要来自 `PyAV` 的 FFmpeg 解码库、`numpy`、Tcl/Tk 和 Pillow。`hooks/hook-babel.py` 只保留中文和英文所需的 Babel 数据，相比默认打包减少了约 30 MB 的语言数据。

**不要把 `dist/` 提交到 Git。** 发布包中的用户日记和个人媒体文件也不应上传；GitHub Release 的附件应由干净的构建生成。

## 单实例

- 使用 Windows 命名互斥量 `Local\MultiDiary_SingleInstance`。
- 第二个实例会查找标题为“多功能日记本”或“MultiDiary”的主窗口并恢复它。
- 新实例退出后不会创建第二个主窗口。

## 界面与动效

- 页面切换时新页面从右侧滑入，旧页面向左退出；返回首页方向相反，过渡约 220 毫秒。
- 右下角提示滑入、停留、渐隐；成功为绿色，警告为橙色，错误为红色。
- 按钮有普通、悬停、按下和焦点状态；输入框聚焦时边框变为强调色。
- 设置页修改选项时原地更新，不销毁重建页面，不闪烁。

## 异常处理

- 启动缺少依赖：显示错误提示，并建议执行 `python -m pip install -r requirements.txt`。
- 日期无效或晚于今天：阻止保存，右下角橙色提示。
- 没有媒体、转写文字和总结：阻止保存，右下角橙色提示。
- 媒体复制失败或数据库写入失败：清理本次复制的文件，原文件保留。
- 媒体文件缺失：查日记页显示提示，不触发播放或打开。
- 音频损坏：跳过坏包继续解码；整个文件失败时红色错误提示。
- 视频缩略图无法生成：显示“无法生成预览”，仍可点击系统播放器打开。
- 搜索失败：右下角红色提示。

## 手动验收清单

1. 启动 `python main.py`，首页显示“多功能日记本”，包含写日记、查日记、设置三个入口；首页没有搜索按钮。
2. 写日记页日期默认今天，不能选择未来日期。
3. 选择一条音频、一张照片、一段视频，填写文字后保存，三者都能成功入库并出现在查日记页。
4. 单独保存一条只有照片或只有视频的日记，可以成功。
5. 在复制模式下保存，原媒体文件仍然存在；在移动模式下保存，原文件被删除，媒体目录中保留副本。
6. 保存后媒体列表和文字被清空，日期保留。
7. 查日记页为左右两栏，左侧日历和播放器、右侧日记内容；显示媒体缩略图和文字，同一天多条记录按创建时间排列。
8. 播放音频、暂停、继续、拖动进度条和切换倍速都正常。
9. 音频“点击播放”链接和左侧下拉框都能选择并播放对应录音。
10. 点击照片缩略图打开图片查看器；“用系统程序打开”可以调用系统程序。
11. 点击视频的“点击用系统播放器打开”，系统默认播放器打开视频。
12. 搜索中文关键字和英文关键字，结果包含匹配片段；点击结果跳到对应日期。
13. 同一日期搜索无效、空关键字或特殊字符 `%`、`_` 不会报错。
14. 设置页修改默认媒体处理方式、语言和存储位置后自动保存；切换语言时页面不闪烁。
15. 存储位置更改后，`diary.db`、`audio/`、`images/`、`videos/` 都复制到新位置。
16. 使用旧版 `diary.db` 启动，新数据库自动迁移，旧音频记录仍可播放。
17. 重复启动程序只出现一个主窗口，已有窗口会被恢复和激活。
18. 页面切换动画、右下角提示和错误提示正常显示。
19. 缺少媒体文件时不会尝试播放或打开，并显示文件不存在提示。
20. 打包后的 MultiDiary.exe 可以启动，onedir 和 onefile 版本都能正常进入首页。
21. 删除 `settings.json` 后首次启动，界面语言与系统界面语言匹配（中文系统为简体中文，其他系统为 English）；在设置中修改语言后会保存该选择。

## 常见问题

### 提示 `No module named 'tkcalendar'`、`'PIL'`、`'av'`、`'sounddevice'` 或 `'numpy'`

在项目目录执行：

```powershell
python -m pip install -r requirements.txt
```

### 为什么视频不在应用内播放

视频第一版通过 Windows 默认播放器打开，应用只负责存储、缩略图和时长显示。这样避免把媒体播放器做得过重。

### 音频有部分损坏但还能播放吗

可以。个别损坏数据包会被跳过，其余内容继续播放；整个文件都无法解码时会显示错误提示。

### 搜索会不会搜索媒体文件名

不会。搜索范围是转写文字和总结。

### 换电脑或重装后如何保留日记

请把当前 `data/` 整个目录和 `settings.json` 一起备份；移动到新电脑时，把 `data/` 放在新程序 exe 旁边即可。设置里改过存储位置时，请以设置页显示的目录为准。

## Python 打包和发布约定

- 可执行文件和 release 附件使用英文名称，例如 `MultiDiary.exe`、`MultiDiary-v1.1.2-windows-onedir.zip`。
- Release 标题使用英文，例如 `MultiDiary v1.1.2`。
- 不要把 `data/`、`settings.json` 或个人媒体文件打进发布压缩包。
- `.gitignore` 已忽略 `data/`、`settings.json`、`dist/`、`build/` 和 `*.spec`。
