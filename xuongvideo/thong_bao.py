"""Thông báo lên máy kèm âm báo. Trên Windows dùng thông báo hệ thống qua PowerShell."""
from __future__ import annotations

import subprocess
import sys


def bao_len_may(tieu_de: str, noi_dung: str) -> None:
    if sys.platform == "win32":
        try:
            import winsound

            winsound.MessageBeep(winsound.MB_ICONHAND)
        except Exception:
            pass
        ps = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null;"
            "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
            "$t = $x.GetElementsByTagName('text');"
            "$t.Item(0).AppendChild($x.CreateTextNode($env:TB_TIEU_DE)) | Out-Null;"
            "$t.Item(1).AppendChild($x.CreateTextNode($env:TB_NOI_DUNG)) | Out-Null;"
            "$n = [Windows.UI.Notifications.ToastNotification]::new($x);"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Xuong video').Show($n)"
        )
        import os

        env = {**os.environ, "TB_TIEU_DE": tieu_de, "TB_NOI_DUNG": noi_dung}
        subprocess.Popen(["powershell", "-NoProfile", "-Command", ps], env=env,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        print("\a", end="", flush=True)
    print(f"\n[THÔNG BÁO] {tieu_de}: {noi_dung}\n", flush=True)
