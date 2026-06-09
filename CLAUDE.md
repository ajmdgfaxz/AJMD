# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

桌面番茄钟 (Pomodoro Timer) — 一个 Python + tkinter 开发的跨平台桌面应用。

## Commands

```bash
python tomato_clock.py          # 启动应用
```

## Architecture

Single-file application (`tomato_clock.py`) with three classes:

### `SettingsManager` — 设置和统计管理
- 数据存储在 `%APPDATA%/TomatoClock/` (Windows) 或对应平台路径
- 文件：`settings.json`（时间设置）+ `stats.json`（每日/累计统计）
- 提供属性接口：`work_time`, `short_break`, `long_break`, `long_break_interval`
- `record_completion(work_seconds)` — 记录完成的番茄

### `SoundManager` — 声音通知
- Windows 用 `winsound.Beep`，macOS 用 `os.system("afplay")`，Linux 用 `paplay`/`aplay`

### `TomatoClock` — 主应用 (tkinter.Tk)
- **UI 分区**：标题+模式切换区 → 圆形计时器显示区 → 控制按钮区 → 统计信息区
- **三种模式**：工作(MODE_WORK) / 短休(MODE_SHORT_BREAK) / 长休(MODE_LONG_BREAK)
- **计时逻辑**：`_timer_tick()` 每秒回调，更新进度弧和显示
- **进度弧**：`tk.Canvas.create_arc()` 绘制，从 12 点方向顺时针
- **统计**：记录每日完成数和总完成数

### 关键方法
- `_update_circle_progress(fraction)` — 更新圆形进度
- `toggle_start_pause()` / `start_timer()` / `pause_timer()` / `reset_timer()`
- `switch_mode(mode)` — 切换工作/休息模式
- `_on_timer_complete()` — 计时完成时触发（声音+通知+统计）
- `_open_settings()` — 打开设置对话框

### 快捷键
| 按键 | 功能 |
|------|------|
| Space | 开始/暂停 |
| Esc | 重置 |
| Ctrl+S | 设置 |

## Key Notes

- 使用 `create_arc(..., style="arc")` 画圆弧进度，Windows Tk 8.6 不支持 `capstyle` 参数
- 颜色方案按模式（work/short_break/long_break）定义在 `COLORS` 字典
- 数据目录通过应用名 `TomatoClock` 自动创建在系统标准位置
