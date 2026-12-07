"""Read WakaTime stats with OAuth, without exposing credentials in diagnostics."""
from collections import Counter
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode


def duration_text(seconds):
    hours,minutes=divmod(int(seconds)//60,60)
    parts=[]
    if hours: parts.append(f"{hours} hr" if hours==1 else f"{hours} hrs")
    if minutes: parts.append(f"{minutes} min" if minutes==1 else f"{minutes} mins")
    return ' '.join(parts) or ('<1 min' if seconds else '0 mins')


def summary_languages(days):
    if not isinstance(days,list):
        raise ValueError('Invalid daily summaries')
    result={'is_up_to_date':True}
    for field in ('languages','editors','categories'):
        if field!='languages' and not all(field in day for day in days):
            continue
        seconds=Counter()
        for day in days:
            for row in day[field]:
                seconds[row['name']]+=max(0,float(row['total_seconds']))
        total=sum(seconds.values())
        result[field]=[dict(name=name,text=duration_text(value),percent=100*value/total)
                       for name,value in sorted(seconds.items(),key=lambda item:(-item[1],item[0])) if value]
    if all('projects' in day for day in days):
        # Count distinct projects without sending their names or file paths to the profile.
        names={r['name'].strip().casefold() for day in days for r in day['projects']
               if r.get('name') and r['total_seconds']>0}
        result['project_count']=len(names-{'unknown project','unknown',''})
    if all('grand_total' in day for day in days):
        result['total']=duration_text(sum(day['grand_total']['total_seconds'] for day in days))
    return result


def load_weekly(fetch, access_token='', legacy_key='', *, end=None):
    credential = (access_token or legacy_key).strip()
    if not credential:
        return None, 'WakaTime 尚未連接', '連接 WakaTime 後自動顯示最近 7 天的編碼時間。'
    try:
        headers={'Authorization':'Bearer '+credential,'Accept':'application/json'}
        base='https://api.wakatime.com/api/v1/users/current/'
        if end is None:
            weekly=fetch(base+'stats/last_7_days',headers=headers)['data']
        else:
            query=urlencode({'start':(end-timedelta(days=6)).isoformat(),'end':end.isoformat(),'timezone':'Asia/Shanghai'})
            weekly=summary_languages(fetch(base+'summaries?'+query,headers=headers)['data'])
        if not isinstance(weekly, dict) or not isinstance(weekly.get('languages'), list):
            raise ValueError('Invalid statistics response')
        if weekly.get('is_up_to_date') is False:
            return weekly, 'WakaTime · 統計更新中', 'WakaTime 正在計算最近 7 天的編碼時間。'
        return weekly, '最近 7 天 · WakaTime', '在已啟用 WakaTime 的編輯器中編碼後自動累積。'
    except HTTPError as error:
        error.close()
        # Never log response bodies or exception messages: they may contain secrets.
        print(f'::warning::WakaTime stats request returned HTTP {error.code}')
        if error.code in (401, 403):
            return None, 'WakaTime 需要更新授權', '請在 Actions secret 中設定個人 OAuth token。'
        if error.code == 429:
            return None, 'WakaTime 稍後重試', '請求暫時受限，將於下次自動更新時重試。'
    except (URLError, TimeoutError, OSError):
        print('::warning::WakaTime stats request failed: network unavailable')
    except (KeyError, TypeError, ValueError):
        print('::warning::WakaTime returned an invalid statistics response')
    return None, 'WakaTime 暫時無法更新', '統計讀取失敗，將於下次自動更新時重試。'
