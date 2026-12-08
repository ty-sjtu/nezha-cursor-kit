# 哪吒版 · Windows 动态鼠标指针

17 种状态，17 套动作。正常选择时插兜歪嘴笑，等待时踩风火轮翻跟头，链接选择时勾手挑衅。每种动作有 4 个关键帧，动画不会移动点击热点。

![17 种鼠标状态与对应动作的循环总览](./哪吒版-17种动作.gif)

## 下载与安装

1. 在仓库主页点 **Code → Download ZIP**，完整解压。也可以克隆仓库。
2. 打开能看到 17 个 `.ani` 文件的文件夹，双击 **install.cmd**。只更改当前 Windows 用户的鼠标指针，不需要 Python、联网或管理员权限。
3. 想换回去，双击 **restore.cmd**，恢复首次安装前备份的指针设置。不要提前删除当前用户目录中的备份。

只想验证而不应用？在解压目录打开 PowerShell，运行 `powershell.exe -NoProfile -File .\theme.ps1 -Mode Check`。下载文件被系统拦截时，请先核对来源并参阅 [安装说明](安装说明.txt)，不要关闭系统安全设置。

## 文件与制作

- 根目录的 17 个 ANI 就是最终文件；四张源动作图为 `atlas-a.png` 至 `atlas-d.png`。详细的 Windows 角色、文件、动作和逐帧时长对应关系见 [manifest.json](manifest.json)。
- 如需重新生成：在 Windows 上用 Python 3.11 安装 `requirements.txt` 中的依赖，依次执行 `python build_animation.py`、`python -m unittest discover -v`。构建会用随附图集重建指针和预览。
- 如需另外打成单独的运行包，执行 `python package_release.py`。根目录本身也可直接安装，并不依赖 Releases。

这是非官方同人制作。程序代码使用 [MIT](LICENSE)；该许可证不包含电影角色的美术权利，详见 [素材说明](ARTWORK.txt)。安装流程布局参考 [奶蛙指针项目](https://github.com/65636/naiwa-cursor)；本项目使用自己的脚本、图集和动态指针，未收录奶蛙素材。
