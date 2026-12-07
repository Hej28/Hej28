"""Connect the Mac preview to WakaTime without putting the token in a shell or chat."""
from datetime import datetime
import hmac
import subprocess
import sys
import webbrowser
from zoneinfo import ZoneInfo

from update_profile import weekly_metrics

SERVICE='Hej28 Workshop WakaTime'
OAUTH='https://wakatime.com/oauth'


def prompt(message):
    # osascript returns the hidden answer to this process's private pipe.
    script='''
on run argv
    activate
    set reply to display dialog (item 1 of argv) with title "连接 WakaTime" default answer "" with hidden answer buttons {"取消", "连接"} default button "连接" cancel button "取消"
    return text returned of reply
end run'''
    result=subprocess.run(['/usr/bin/osascript','-e',script,message],capture_output=True,text=True)
    if result.returncode: return None
    return result.stdout.strip()


def message(text):
    script='on run argv\nactivate\ndisplay dialog (item 1 of argv) with title "WakaTime" buttons {"好"} default button "好"\nend run'
    subprocess.run(['/usr/bin/osascript','-e',script,text],capture_output=True)


def save(token):
    # Hex input goes to security's stdin. Only the item name appears in argv.
    command=f'add-generic-password -U -a Hej28 -s "{SERVICE}" -X {token.encode().hex()}\n'
    result=subprocess.run(['/usr/bin/security','-i'],input=command,text=True,capture_output=True)
    if result.returncode: return False
    check=subprocess.run(['/usr/bin/security','find-generic-password','-a','Hej28','-s',SERVICE,'-w'],capture_output=True)
    return check.returncode==0 and hmac.compare_digest(check.stdout.rstrip(b'\r\n'),token.encode())


def connect():
    if '--open-page' in sys.argv:
        webbrowser.open(OAUTH)
    instructions='请粘贴 WakaTime 的 Personal OAuth Token，然后点「连接」。粘贴成功会显示圆点。\n\n如果还没复制令牌，可以用 ⌘Tab 切回 Safari 的 WakaTime 授权页。'
    while True:
        token=prompt(instructions)
        if token is None: return
        if not token or any(ch.isspace() for ch in token):
            instructions='输入框需要完整的 Personal OAuth Token。请复制后按 ⌘V，看到圆点再点「连接」。'
            continue
        data=weekly_metrics(datetime.now(ZoneInfo('Asia/Shanghai')),token)
        if data['weekly_state']=='unavailable':
            instructions='WakaTime 未能读取编码时长。请确认网络连接，并从 wakatime.com/oauth 复制有读取编码统计权限的 Personal OAuth Token，然后重试。'
            continue
        if not save(token):
            message('WakaTime 已验证，但 Mac 钥匙串保存失败。请解锁登录钥匙串，再打开连接入口。')
            return
        print('WakaTime summaries authorized and saved.',flush=True)
        message('连接成功，已验证编码时长读取权限。工作台会在下一次自动刷新时显示最新统计。')
        return


if __name__=='__main__':
    connect()
