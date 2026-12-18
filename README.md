# FNF-WebFFTPlayer
FNF WebFFTPlayer，基于板栗网页播放器，但是修改为了WeekEND1的音响可视化。
# 详细介绍
可视化通过图片积木柱:读取同目录的 visualizer-bars.png，15 格等宽，每格一根柱子，从底部逐块露出
fft-size 固定 256、bars 固定 15，界面上只显示锁定值，不给调
新增“平滑”滑杆:值越大越迟钝，越小跳得越快(只作用于柱子的跟随速度)，我们更推荐的就是最小值。
现在音乐封面解析的单文件版本使用内嵌的music-metadata.js解析。带python的原版也是使用同目录下的music-metadata.js

## THIS PROJECT IS CREATE BY DOUBAO
## 使用人工智能豆包制作
