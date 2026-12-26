# vendor（可选离线包）

把 `installer_debian_x64_2.5.18.deb` 放到本目录（文件名 `v2raya_2.5.18_x64.deb`）即可离线安装：

```bash
sudo bash install.sh --keep-desktop --v2raya-deb vendor/v2raya_2.5.18_x64.deb
```

- 校验 SHA256：`7903c6d27b3a8c9fe44120bc28d2fbdeebfcef382f99d48ac562323650f61cbe`
- 未提供时 install.sh 会自动从 GitHub Release / API asset 下载并校验。
- 本目录默认不入库大文件（见 .gitignore 说明）；如仓库需要随身分发可自行 `git add`（约 32MB）。
