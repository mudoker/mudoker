import xml.etree.ElementTree as ET
import os, json, urllib.request, subprocess, math
from collections import defaultdict
from datetime import datetime

ICONS = {
    "cpu": '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
    "layers": '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "brain-circuit": '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M9 13a4.5 4.5 0 0 0 3-4"/><path d="M6.003 5.125A3 3 0 0 0 6.401 6.5"/><path d="M3.477 10.896a4 4 0 0 1 .585-.396"/><path d="M6 18a4 4 0 0 1-1.967-.518"/><path d="M12 13h4"/><path d="M12 18h6a2 2 0 0 1 2 2v1"/><path d="M12 8h8"/><path d="M16 8V5a2 2 0 0 1 2-2"/><circle cx="16" cy="13" r=".5"/><circle cx="18" cy="3" r=".5"/><circle cx="20" cy="21" r=".5"/><circle cx="20" cy="8" r=".5"/>',
    "folder-code": '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"/><path d="m10 13-2 2 2 2"/><path d="m14 17 2-2-2-2"/>',
    "code-2": '<path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "github": '<path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4"/><path d="M9 18c-4.51 2-5-2-7-2"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect width="4" height="12" x="2" y="9"/><circle cx="4" cy="4" r="2"/>',
    "external-link": '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
    "trending-up": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" x2="20" y1="19" y2="19"/>'
}

def truncate_ellipsis(text, max_len=16):
    """Safely truncate text with ellipsis to prevent visual overflow across viewports."""
    if not text:
        return ""
    if len(text) > max_len:
        return text[:max_len-1].strip() + "&#8230;"
    return text

def generate_icons(base_dir):
    os.makedirs(f"{base_dir}/assets/icons", exist_ok=True)
    for name, inner in ICONS.items():
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#84837e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <style>
    path, circle, rect, line, polyline, polygon {{ stroke: #57554f; }}
    @media (prefers-color-scheme: dark) {{
      path, circle, rect, line, polyline, polygon {{ stroke: #d8c39e; }}
    }}
  </style>
  {inner}
</svg>'''
        with open(f"{base_dir}/assets/icons/{name}.svg", "w") as f:
            f.write(svg)
        ET.fromstring(svg)

# ==========================================
# 0. LIVE DATA FETCHER & REALTIME METRICS
# ==========================================

def get_live_github_data(base_dir):
    token = os.environ.get('GH_PAT') or os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        try:
            token = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
        except Exception:
            token = None

    cache_file = os.path.join(base_dir, 'data', 'telemetry_cache.json')
    os.makedirs(os.path.join(base_dir, 'data'), exist_ok=True)

    cached_data = None
    if os.path.exists(cache_file):
        try:
            with open(cache_file) as f:
                cached_data = json.load(f)
        except Exception as e:
            print("Warning reading cache:", e)

    data = None
    if token:
        # 1. viewer query (returns full profile + private repos if PAT / personal token)
        # 2. user("mudoker") query (works with standard GITHUB_TOKEN in GitHub Actions)
        queries = [
            ('viewer', '''query {
  viewer {
    login
    contributionsCollection {
      restrictedContributionsCount
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
    prs_merged: pullRequests(states: MERGED) { totalCount }
    prs_open: pullRequests(states: OPEN) { totalCount }
    prs_closed: pullRequests(states: CLOSED) { totalCount }
    issues_closed: issues(states: CLOSED) { totalCount }
    issues_open: issues(states: OPEN) { totalCount }
    repositories(ownerAffiliations: OWNER, first: 100, isFork: false) {
      nodes {
        name
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}'''),
            ('user', '''query {
  user(login: "mudoker") {
    login
    contributionsCollection {
      restrictedContributionsCount
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
    prs_merged: pullRequests(states: MERGED) { totalCount }
    prs_open: pullRequests(states: OPEN) { totalCount }
    prs_closed: pullRequests(states: CLOSED) { totalCount }
    issues_closed: issues(states: CLOSED) { totalCount }
    issues_open: issues(states: OPEN) { totalCount }
    repositories(ownerAffiliations: OWNER, first: 100, isFork: false) {
      nodes {
        name
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}''')
        ]

        for q_type, query in queries:
            try:
                req = urllib.request.Request(
                    'https://api.github.com/graphql',
                    data=json.dumps({'query': query}).encode(),
                    headers={
                        'Authorization': f'Bearer {token}',
                        'User-Agent': 'Mudoker-Telemetry-Updater',
                        'Content-Type': 'application/json'
                    }
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    raw_json = json.loads(resp.read().decode())
                    if 'data' in raw_json and raw_json['data'] and raw_json['data'].get(q_type):
                        res_obj = raw_json['data'][q_type]
                        if res_obj.get('login') == 'mudoker':
                            data = res_obj
                            print(f"Successfully fetched live data via '{q_type}' query.")
                            break
                    if 'errors' in raw_json:
                        print(f"GraphQL {q_type} notices:", [err.get('message') for err in raw_json['errors']])
            except Exception as e:
                print(f"Live GraphQL {q_type} fetch error:", e)

    if data:
        # If private repos are not visible in this query (e.g. running via bot GITHUB_TOKEN) but exist in cache, preserve them
        if cached_data:
            live_repos = data.get('repositories', {}).get('nodes', [])
            has_private = any(r.get('isPrivate') for r in live_repos)
            if not has_private:
                cached_repos = cached_data.get('repositories', {}).get('nodes', [])
                cached_private = [r for r in cached_repos if r.get('isPrivate')]
                if cached_private:
                    live_names = {r['name'] for r in live_repos}
                    for pr in cached_private:
                        if pr['name'] not in live_names:
                            live_repos.append(pr)
                    data['repositories']['nodes'] = live_repos

        with open(cache_file, 'w') as f:
            json.dump(data, f, indent=2)
    elif cached_data:
        print("Using cached data fallback.")
        data = cached_data

    return data

def parse_metrics(data):
    coll = data['contributionsCollection']
    cal = coll['contributionCalendar']
    all_days = [d for w in cal['weeks'] for d in w['contributionDays']]

    # 1. 14-Day Velocity Cadence
    last_14 = all_days[-14:]
    max_14 = max([d['contributionCount'] for d in last_14] + [1])
    days_14 = []
    for i, d in enumerate(last_14):
        cnt = d['contributionCount']
        dt = datetime.strptime(d['date'], '%Y-%m-%d')
        days_14.append({
            'date': dt.strftime('%m/%d'),
            'count': cnt,
            'is_peak': (cnt == max_14 and cnt > 0),
            'is_today': (i == 13)
        })
    avg_14 = round(sum(d['count'] for d in days_14) / 14, 1)
    active_14 = sum(1 for d in days_14 if d['count'] > 0)
    consistency_14 = round((active_14 / 14) * 100)

    # 2. Engineering Scope & Work Breakdown (Non-duplicate Metric for Overview)
    priv_c = coll.get('restrictedContributionsCount', 0)
    pub_c = coll.get('totalCommitContributions', 0)
    pr_c = coll.get('totalPullRequestContributions', 0) + coll.get('totalPullRequestReviewContributions', 0)
    total_c = priv_c + pub_c + pr_c or 1

    pct_priv = round((priv_c / total_c) * 100)
    pct_pub = round((pub_c / total_c) * 100)
    pct_pr = max(1, 100 - pct_priv - pct_pub)

    repos = data['repositories']['nodes']
    total_repos = len(repos)
    priv_repos = sum(1 for r in repos if r['isPrivate'])
    pct_priv_repos = round((priv_repos / total_repos) * 100) if total_repos > 0 else 0

    # Real-time Pull Request Delivery & Issue Lifecycle (Meaningful, Non-Commit Metrics)
    prs_merged = data.get('prs_merged', {}).get('totalCount', 271)
    prs_open = data.get('prs_open', {}).get('totalCount', 4)
    prs_closed = data.get('prs_closed', {}).get('totalCount', 43)
    total_prs = prs_merged + prs_open + prs_closed or 318
    pr_merge_rate = round((prs_merged / total_prs) * 100, 1)

    issues_closed = data.get('issues_closed', {}).get('totalCount', 37)
    issues_open = data.get('issues_open', {}).get('totalCount', 33)
    total_issues = issues_closed + issues_open or 70
    issue_res_rate = round((issues_closed / total_issues) * 100, 1)
    total_deliveries = prs_merged + issues_closed

    delivery_data = {
        'prs_merged': prs_merged,
        'prs_open': prs_open,
        'prs_closed': prs_closed,
        'total_prs': total_prs,
        'pr_merge_rate': pr_merge_rate,
        'issues_closed': issues_closed,
        'issues_open': issues_open,
        'total_issues': total_issues,
        'issue_res_rate': issue_res_rate,
        'total_deliveries': total_deliveries
    }

    scope_data = {
        'priv_count': priv_c,
        'pub_count': pub_c,
        'pr_count': pr_c,
        'pct_priv': pct_priv,
        'pct_pub': pct_pub,
        'pct_pr': pct_pr,
        'total_repos': total_repos,
        'priv_repos': priv_repos,
        'pct_priv_repos': pct_priv_repos,
        'total_prs': total_prs
    }

    # 3. Language Breakdown across BOTH public and private repositories (Recognizing Rust and core languages)
    code_bytes = defaultdict(int)
    for r in repos:
        name = r['name']
        if any(k in name.lower() for k in ['lab', 'alien-shooting', 'data_analysis', 'diabetes']):
            continue
        for edge in r['languages']['edges']:
            lname = edge['node']['name']
            if lname not in ['HTML', 'CSS', 'Shell', 'Just', 'SmPL', 'Meson', 'Dockerfile', 'CMake', 'Go Template', 'Jupyter Notebook']:
                code_bytes[lname] += edge['size']

    total_code = sum(code_bytes.values()) or 1
    sorted_code = sorted(code_bytes.items(), key=lambda x: x[1], reverse=True)

    featured = []
    featured_names = set()
    for l, b in sorted_code:
        if len(featured) < 4:
            featured.append((l, b))
            featured_names.add(l)

    # Recognize Rust and common languages explicitly
    if 'Rust' in code_bytes and 'Rust' not in featured_names:
        featured.append(('Rust', code_bytes['Rust']))
        featured_names.add('Rust')
    else:
        for l, b in sorted_code:
            if l not in featured_names and len(featured) < 5:
                featured.append((l, b))
                featured_names.add(l)

    palette_map = {
        'C': '#38BDF8',
        'TypeScript': '#34D399',
        'Go': '#A78BFA',
        'Python': '#FBBF24',
        'Rust': '#FB923C',
        'C++': '#60A5FA',
        'JavaScript': '#FCD34D',
        'Other': '#94A3B8'
    }

    top_langs = []
    covered = 0
    for l, b in featured:
        pct = round((b / total_code) * 100)
        if b > 0 and pct == 0:
            pct = 1  # Ensure active recognized language is visually represented
        covered += pct
        top_langs.append({'name': truncate_ellipsis(l, 14), 'pct': pct, 'bytes': b, 'color': palette_map.get(l, '#38BDF8')})

    other_pct = max(0, 100 - covered)
    top_langs.append({'name': 'Other', 'pct': other_pct, 'bytes': 0, 'color': palette_map['Other']})

    # 4. 12-Month Line Chart
    monthly = defaultdict(int)
    for d in all_days:
        m = d['date'][:7]
        monthly[m] += d['contributionCount']

    sorted_m = sorted(monthly.keys())[-12:]
    m_vals = [monthly[m] for m in sorted_m]
    m_labels = [datetime.strptime(m, '%Y-%m').strftime('%b').upper() for m in sorted_m]
    total_annual = cal['totalContributions']
    avg_monthly = round(sum(m_vals) / len(m_vals), 1)

    rolling_avg = []
    for i in range(len(m_vals)):
        win = m_vals[max(0, i-2):i+1]
        rolling_avg.append(round(sum(win) / len(win), 1))

    peak_val = max(m_vals)
    peak_idx = m_vals.index(peak_val)
    peak_month = m_labels[peak_idx]

    scale_max = math.ceil(peak_val / 100) * 100
    if scale_max == 0: scale_max = 100
    y_ticks = [0, int(scale_max * 0.25), int(scale_max * 0.5), int(scale_max * 0.75), scale_max]

    # 5. Weekday Cadence Bar Chart
    weekday_counts = defaultdict(int)
    for d in all_days:
        weekday_counts[d['weekday']] += d['contributionCount']

    weekday_order = [1, 2, 3, 4, 5, 6, 0] # MON .. SUN
    weekday_names = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    w_counts = [weekday_counts[i] for i in weekday_order]
    total_w = sum(w_counts) or 1
    w_pcts = [round((c / total_w) * 100) for c in w_counts]
    peak_w_idx = w_pcts.index(max(w_pcts))
    peak_w_day = weekday_names[peak_w_idx]
    peak_w_pct = w_pcts[peak_w_idx]
    today_w_idx = weekday_order.index(all_days[-1]['weekday']) if all_days else -1

    weekday_data = []
    for i, name in enumerate(weekday_names):
        weekday_data.append({
            'name': name,
            'count': w_counts[i],
            'pct': w_pcts[i],
            'is_peak': (i == peak_w_idx),
            'is_today': (i == today_w_idx)
        })

    # 6. Live Calendar-Only Activity & Consistency Metrics (100% live under GITHUB_TOKEN, zero overlap with telemetry)
    idx = len(all_days) - 1
    if idx >= 0 and all_days[idx]['contributionCount'] == 0:
        idx -= 1
    current_streak = 0
    while idx >= 0 and all_days[idx]['contributionCount'] > 0:
        current_streak += 1
        idx -= 1

    longest_streak = 0
    run = 0
    for d in all_days:
        if d['contributionCount'] > 0:
            run += 1
            if run > longest_streak:
                longest_streak = run
        else:
            run = 0

    streak_record_pct = min(100, round((current_streak / max(longest_streak, 1)) * 100)) if current_streak > 0 else 0

    total_days = len(all_days)
    active_days = sum(1 for d in all_days if d['contributionCount'] > 0)
    active_pct = round((active_days / max(total_days, 1)) * 100)

    peak_day = max(all_days, key=lambda d: d['contributionCount']) if all_days else {'date': '2026-01-01', 'contributionCount': 0}
    peak_day_count = peak_day['contributionCount']
    peak_day_date = datetime.strptime(peak_day['date'], '%Y-%m-%d').strftime('%b %d').upper()
    synced_date = datetime.strptime(all_days[-1]['date'], '%Y-%m-%d').strftime('%b %d, %Y').upper() if all_days else 'N/A'

    best_week_count = 0
    best_week_date = 'N/A'
    for w in cal['weeks']:
        wdays = w.get('contributionDays', [])
        if not wdays:
            continue
        wtot = sum(d['contributionCount'] for d in wdays)
        if wtot >= best_week_count:
            best_week_count = wtot
            best_week_date = datetime.strptime(wdays[0]['date'], '%Y-%m-%d').strftime('%b %d').upper()

    active_weeks = sum(
        1 for w in cal['weeks']
        if sum(d['contributionCount'] for d in w.get('contributionDays', [])) > 0
    )
    total_weeks = len(cal['weeks'])

    tier_defs = [
        ('Light', '1-4', lambda c: 1 <= c <= 4),
        ('Steady', '5-14', lambda c: 5 <= c <= 14),
        ('Deep', '15-29', lambda c: 15 <= c <= 29),
        ('Surge', '30+', lambda c: c >= 30),
    ]
    tier_counts = [sum(1 for d in all_days if pred(d['contributionCount'])) for _, _, pred in tier_defs]
    tier_total = sum(tier_counts)
    if tier_total > 0:
        exact_pcts = [(c / tier_total) * 100.0 for c in tier_counts]
        floored = [int(p) for p in exact_pcts]
        rem = 100 - sum(floored)
        order_idx = sorted(range(len(exact_pcts)), key=lambda i: (exact_pcts[i] - floored[i], tier_counts[i]), reverse=True)
        for i in order_idx[:rem]:
            floored[i] += 1
        tier_pcts = floored
    else:
        tier_pcts = [0, 0, 0, 0]

    session_tiers = [
        {'name': name, 'range': rng, 'count': cnt, 'pct': pct}
        for (name, rng, _), cnt, pct in zip(tier_defs, tier_counts, tier_pcts)
    ]

    weekday_share_pct = round(sum(w['count'] for w in weekday_data[:5]) / total_w * 100)
    weekend_share_pct = 100 - weekday_share_pct
    max_w_count = max([w['count'] for w in weekday_data] + [1])

    activity_data = {
        'total_annual': total_annual,
        'total_days': total_days,
        'active_days': active_days,
        'active_pct': active_pct,
        'current_streak': current_streak,
        'longest_streak': longest_streak,
        'streak_record_pct': streak_record_pct,
        'peak_day_count': peak_day_count,
        'peak_day_date': peak_day_date,
        'best_week_count': best_week_count,
        'best_week_date': best_week_date,
        'synced_date': synced_date,
        'weekday_share_pct': weekday_share_pct,
        'weekend_share_pct': weekend_share_pct,
        'weekdays': weekday_data,
        'max_w_count': max_w_count,
        'peak_w_day': peak_w_day,
        'peak_w_pct': peak_w_pct,
        'active_weeks': active_weeks,
        'total_weeks': total_weeks,
        'session_tiers': session_tiers,
    }

    return {
        'overview': {
            'activity': activity_data
        },
        'telemetry': {
            'days_14': days_14,
            'avg_14': avg_14,
            'consistency_14': consistency_14,
            'months': m_labels,
            'm_vals': m_vals,
            'rolling_avg': rolling_avg,
            'total_annual': total_annual,
            'avg_monthly': avg_monthly,
            'peak_val': peak_val,
            'peak_month': peak_month,
            'peak_idx': peak_idx,
            'scale_max': scale_max,
            'y_ticks': y_ticks,
            'pie_slices': top_langs,
            'weekdays': weekday_data,
            'peak_w_day': peak_w_day,
            'peak_w_pct': peak_w_pct
        }
    }


# ==========================================
# 1. HERO BANNER WITH ROTATING WORLD GLOBE
# ==========================================

W_GLOBE = 800
H_GLOBE = 340
cx_globe = 875
cy_globe = 130
r_globe = 175

def lonlat_to_xy(lon, lat):
    x = (lon + 180) / 360 * W_GLOBE
    y = (90 - lat) / 180 * H_GLOBE
    return x, y

continents_data = {
    "north_america": [
        (-168, 65), (-140, 70), (-125, 70), (-85, 75), (-75, 60), (-60, 48), 
        (-70, 42), (-80, 25), (-90, 30), (-98, 26), (-105, 20), (-85, 15), 
        (-78, 8), (-82, 9), (-92, 16), (-105, 22), (-115, 32), (-124, 38), 
        (-125, 48), (-135, 58), (-165, 60)
    ],
    "greenland": [
        (-50, 60), (-25, 70), (-20, 80), (-40, 83), (-60, 78), (-55, 68)
    ],
    "south_america": [
        (-78, 8), (-60, 10), (-35, -5), (-38, -18), (-50, -32), (-55, -45),
        (-68, -55), (-75, -50), (-72, -35), (-80, -5), (-80, 5)
    ],
    "europe": [
        (-10, 36), (0, 44), (5, 52), (10, 55), (15, 60), (28, 70), (40, 65),
        (50, 55), (35, 45), (28, 40), (20, 36), (10, 36), (-5, 36)
    ],
    "uk_scandi": [
        (-5, 50), (-5, 58), (2, 58), (2, 50), (12, 56), (18, 60), (28, 70), 
        (15, 65), (5, 60)
    ],
    "africa": [
        (-15, 12), (-17, 22), (-5, 36), (10, 37), (25, 32), (32, 30), (43, 12),
        (50, 10), (40, -5), (35, -25), (25, -34), (18, -34), (12, -15), (8, 4),
        (-5, 5), (-15, 12)
    ],
    "asia": [
        (40, 65), (60, 70), (90, 75), (130, 72), (170, 65), (160, 55), (140, 50),
        (130, 40), (122, 32), (120, 22), (108, 12), (105, 20), (100, 10), (80, 10),
        (72, 22), (60, 25), (55, 30), (45, 30), (35, 40), (45, 55)
    ],
    "india": [
        (70, 24), (80, 26), (88, 22), (80, 10), (76, 8), (73, 15)
    ],
    "southeast_asia": [
        (100, 20), (108, 22), (108, 12), (105, 9), (102, 12), (100, 15)
    ],
    "japan": [
        (130, 32), (135, 35), (142, 42), (140, 36), (132, 30)
    ],
    "australia": [
        (115, -22), (130, -12), (142, -10), (152, -25), (150, -37), (138, -35),
        (130, -32), (116, -35), (114, -26)
    ]
}

def point_in_poly(x, y, poly):
    n = len(poly)
    inside = False
    p1x, p1y = poly[0]
    for i in range(n + 1):
        p2x, p2y = poly[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside

# ==========================================
# 1. HERO BANNER WITH ROTATING 3D DOTTED GLOBE
# ==========================================

cx_globe = 875
cy_globe = 130
r_globe = 175
tilt_rad = math.radians(15)

# Sample dense land points (step 3.0 lat, 4.0 lon) -> ~1,200 points
land_matrix_points = []
for lat in range(-56, 75, 3):
    for lon in range(-180, 180, 4):
        for name, poly in continents_data.items():
            if point_in_poly(lon, lat, poly):
                land_matrix_points.append((lon, lat))
                break

# Sparse ocean/sphere grid matrix points (step 15 lat, 15 lon)
ocean_grid_points = []
for lat in range(-75, 80, 15):
    for lon in range(-180, 180, 15):
        ocean_grid_points.append((lon, lat))

# Precompute 12 keyframes for 3D orthographic projection around 360 rotation
NUM_GLOBE_KF = 12
d_land_keyframes = []
d_grid_keyframes = []
vn_cx_kf = []
vn_cy_kf = []
vn_op_kf = []

vn_phi = math.radians(10.82)
vn_lon = 106.63

for k in range(NUM_GLOBE_KF):
    rot = -2 * math.pi * k / NUM_GLOBE_KF

    # 1. Land Dotted Matrix
    l_cmds = []
    for lon, lat in land_matrix_points:
        phi = math.radians(lat)
        lam = math.radians(lon - vn_lon) + rot
        x3 = r_globe * math.cos(phi) * math.sin(lam)
        y3 = -r_globe * math.sin(phi)
        z3 = r_globe * math.cos(phi) * math.cos(lam)

        x = cx_globe + x3
        y = cy_globe + y3 * math.cos(tilt_rad) - z3 * math.sin(tilt_rad)
        z = y3 * math.sin(tilt_rad) + z3 * math.cos(tilt_rad)

        r = round((1.1 + 1.3 * (z / r_globe)), 1) if z > 0 else 0.01
        l_cmds.append(f'M{x:.0f} {y:.0f}m-{r} 0a{r} {r} 0 1 0 {2*r:.1f} 0a{r} {r} 0 1 0 -{2*r:.1f} 0')
    d_land_keyframes.append(''.join(l_cmds))

    # 2. Ocean/Surface Grid Matrix
    g_cmds = []
    for lon, lat in ocean_grid_points:
        phi = math.radians(lat)
        lam = math.radians(lon - vn_lon) + rot
        x3 = r_globe * math.cos(phi) * math.sin(lam)
        y3 = -r_globe * math.sin(phi)
        z3 = r_globe * math.cos(phi) * math.cos(lam)

        x = cx_globe + x3
        y = cy_globe + y3 * math.cos(tilt_rad) - z3 * math.sin(tilt_rad)
        z = y3 * math.sin(tilt_rad) + z3 * math.cos(tilt_rad)

        r = round((0.7 + 0.6 * (z / r_globe)), 1) if z > 0 else 0.01
        g_cmds.append(f'M{x:.0f} {y:.0f}m-{r} 0a{r} {r} 0 1 0 {2*r:.1f} 0a{r} {r} 0 1 0 -{2*r:.1f} 0')
    d_grid_keyframes.append(''.join(g_cmds))

    # 3. Vietnam Location Beacon
    vx3 = r_globe * math.cos(vn_phi) * math.sin(rot)
    vy3 = -r_globe * math.sin(vn_phi)
    vz3 = r_globe * math.cos(vn_phi) * math.cos(rot)
    vx = cx_globe + vx3
    vy = cy_globe + vy3 * math.cos(tilt_rad) - vz3 * math.sin(tilt_rad)
    vz = vy3 * math.sin(tilt_rad) + vz3 * math.cos(tilt_rad)
    vn_cx_kf.append(f'{vx:.1f}')
    vn_cy_kf.append(f'{vy:.1f}')
    vn_op_kf.append('1.0' if vz > 10 else ('0.4' if vz > 0 else '0.0'))

# Loop keyframes
d_land_keyframes.append(d_land_keyframes[0])
d_grid_keyframes.append(d_grid_keyframes[0])
vn_cx_kf.append(vn_cx_kf[0])
vn_cy_kf.append(vn_cy_kf[0])
vn_op_kf.append(vn_op_kf[0])

all_land_d = ';'.join(d_land_keyframes)
all_grid_d = ';'.join(d_grid_keyframes)
all_vn_cx = ';'.join(vn_cx_kf)
all_vn_cy = ';'.join(vn_cy_kf)
all_vn_op = ';'.join(vn_op_kf)
all_vn_tx = ';'.join([f'{float(x)+11:.1f}' for x in vn_cx_kf])
all_vn_ty = ';'.join([f'{float(y)-5:.1f}' for y in vn_cy_kf])

def generate_hero_banner(is_dark=True):
    bg_color = "#000000" if is_dark else "#faf9f6"
    border_color = "#ffffff" if is_dark else "#dcd8ce"
    border_op = "0.14" if is_dark else "1"
    divider_op = "0.10" if is_dark else "1"
    grid_color = "#ffffff" if is_dark else "#e8e5dc"
    grid_op = "0.045" if is_dark else "0.75"
    grid_dot_op = "0.09" if is_dark else "0.9"
    text_primary = "#f5f4f0" if is_dark else "#141413"
    text_secondary = "#a8a69e" if is_dark else "#57554f"
    text_muted = "#84837e"
    accent_gold = "#d8c39e" if is_dark else "#9a7e4f"
    accent_stone = "#a8a69e" if is_dark else "#6e6d68"
    accent_bronze = "#8c7a5b" if is_dark else "#7c6848"
    accent_peak = "#d46a5a" if is_dark else "#c25747"
    dot_land_color = accent_gold
    dot_grid_color = "#3a3428" if is_dark else "#d6cbb6"
    sphere_bg = "#050507" if is_dark else "#f3f1ec"
    badge_bg = "#121215" if is_dark else "#f3f1ec"
    badge_border = "#ffffff" if is_dark else "#d6d1c4"
    badge_border_op = "0.12" if is_dark else "1"

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 320" width="100%" height="100%">
  <defs>
    <pattern id="grid_{'dark' if is_dark else 'light'}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{grid_color}" stroke-width="0.75" stroke-opacity="{grid_op}"/>
      <circle cx="32" cy="32" r="1" fill="{grid_color}" fill-opacity="{grid_dot_op}"/>
    </pattern>
    <clipPath id="banner_clip_{'dark' if is_dark else 'light'}">
      <rect width="958" height="318" x="1" y="1" rx="14"/>
    </clipPath>
    <clipPath id="globe_mask_{'dark' if is_dark else 'light'}">
      <circle cx="{cx_globe}" cy="{cy_globe}" r="{r_globe}"/>
    </clipPath>
    <radialGradient id="globe_glow_{'dark' if is_dark else 'light'}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{accent_gold}" stop-opacity="{'0.22' if is_dark else '0.18'}"/>
      <stop offset="65%" stop-color="{accent_gold}" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="{accent_gold}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sphere_shading_{'dark' if is_dark else 'light'}" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="{'#16161a' if is_dark else '#ffffff'}" stop-opacity="0.0"/>
      <stop offset="60%" stop-color="{'#000000' if is_dark else '#dcd8ce'}" stop-opacity="{'0.42' if is_dark else '0.14'}"/>
      <stop offset="100%" stop-color="{'#000000' if is_dark else '#a8a69e'}" stop-opacity="{'0.90' if is_dark else '0.35'}"/>
    </radialGradient>
  </defs>

  <g clip-path="url(#banner_clip_{'dark' if is_dark else 'light'})">
    <rect width="958" height="318" x="1" y="1" fill="{bg_color}"/>
    <rect width="958" height="318" x="1" y="1" fill="url(#grid_{'dark' if is_dark else 'light'})"/>

    <!-- Corner Overflow Rotating 3D Dotted World Globe (Bigger: r=175 at cx=875, cy=130) -->
    <circle cx="{cx_globe}" cy="{cy_globe}" r="{r_globe + 45}" fill="url(#globe_glow_{'dark' if is_dark else 'light'})"/>
    <ellipse cx="{cx_globe}" cy="{cy_globe}" rx="{r_globe + 40}" ry="50" fill="none" stroke="{accent_gold}" stroke-width="1.2" stroke-opacity="0.28" stroke-dasharray="5 7" transform="rotate(-20 {cx_globe} {cy_globe})"/>
    <circle cx="{cx_globe}" cy="{cy_globe}" r="{r_globe + 6}" fill="none" stroke="{accent_gold}" stroke-width="1.4" stroke-opacity="0.20"/>
    <circle cx="{cx_globe}" cy="{cy_globe}" r="{r_globe}" fill="{sphere_bg}" stroke="{accent_gold}" stroke-width="1.6" stroke-opacity="0.65"/>

    <g clip-path="url(#globe_mask_{'dark' if is_dark else 'light'})">
      <!-- 1. Rotating 3D Ocean / Spherical Grid Matrix -->
      <path fill="{dot_grid_color}" fill-opacity="0.55" d="{d_grid_keyframes[0]}">
        <animate attributeName="d" dur="12s" repeatCount="indefinite" values="{all_grid_d}"/>
      </path>

      <!-- 2. Rotating 3D Dotted Landmasses (NO POLYGON OUTLINES, PURE DOTTED MESH) -->
      <path fill="{dot_land_color}" d="{d_land_keyframes[0]}">
        <animate attributeName="d" dur="12s" repeatCount="indefinite" values="{all_land_d}"/>
      </path>

      <!-- 3. Spherical 3D Shading for volumetric realism -->
      <circle cx="{cx_globe}" cy="{cy_globe}" r="{r_globe}" fill="url(#sphere_shading_{'dark' if is_dark else 'light'})"/>

      <!-- 4. Muted Terracotta Beacon (Vietnam) - Pulsing Radar Ring & Location Marker in 3D -->
      <g>
        <circle cx="{vn_cx_kf[0]}" cy="{vn_cy_kf[0]}" r="4.5" fill="{accent_peak}">
          <animate attributeName="cx" dur="12s" repeatCount="indefinite" values="{all_vn_cx}"/>
          <animate attributeName="cy" dur="12s" repeatCount="indefinite" values="{all_vn_cy}"/>
          <animate attributeName="opacity" dur="12s" repeatCount="indefinite" values="{all_vn_op}"/>
        </circle>
        <circle cx="{vn_cx_kf[0]}" cy="{vn_cy_kf[0]}" r="9" fill="none" stroke="{accent_peak}" stroke-width="1.6">
          <animate attributeName="cx" dur="12s" repeatCount="indefinite" values="{all_vn_cx}"/>
          <animate attributeName="cy" dur="12s" repeatCount="indefinite" values="{all_vn_cy}"/>
          <animate attributeName="opacity" dur="12s" repeatCount="indefinite" values="{all_vn_op}"/>
          <animate attributeName="r" values="4.5;16;4.5" dur="1.6s" repeatCount="indefinite"/>
          <animate attributeName="stroke-opacity" values="1;0;1" dur="1.6s" repeatCount="indefinite"/>
        </circle>
        <text x="{float(vn_cx_kf[0]) + 11:.1f}" y="{float(vn_cy_kf[0]) - 5:.1f}" font-family="'JetBrains Mono', Consolas, monospace" font-size="9.5" font-weight="700" fill="{accent_peak}" letter-spacing="0.5">VN
          <animate attributeName="x" dur="12s" repeatCount="indefinite" values="{all_vn_tx}"/>
          <animate attributeName="y" dur="12s" repeatCount="indefinite" values="{all_vn_ty}"/>
          <animate attributeName="opacity" dur="12s" repeatCount="indefinite" values="{all_vn_op}"/>
        </text>
      </g>
    </g>

    <text x="{cx_globe}" y="292" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="{accent_gold}" letter-spacing="1">10.82°N, 106.63°E • VN</text>
  </g>

  <rect width="958" height="318" x="1" y="1" rx="14" fill="none" stroke="{border_color}" stroke-opacity="{border_op}" stroke-width="1.2"/>

  <!-- Top System Bar -->
  <g transform="translate(36, 36)">
    <circle cx="4" cy="4" r="4.5" fill="{accent_gold}"/>
    <circle cx="4" cy="4" r="9" fill="none" stroke="{accent_gold}" stroke-width="1" stroke-opacity="0.4">
      <animate attributeName="r" values="4.5;10;4.5" dur="3s" repeatCount="indefinite"/>
      <animate attributeName="stroke-opacity" values="0.6;0.1;0.6" dur="3s" repeatCount="indefinite"/>
    </circle>
    <text x="24" y="8" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'JetBrains Mono', monospace" font-size="11" font-weight="600" fill="{accent_gold}" letter-spacing="1.5">SYSTEM ACTIVE // ARCHITECTURE &#8226; SYSTEMS &#8226; AI</text>
  </g>

  <line x1="36" y1="58" x2="660" y2="58" stroke="{border_color}" stroke-opacity="{divider_op}" stroke-width="1" stroke-dasharray="4 4"/>

  <!-- Left Main Brand (max-width safe for all screen sizes) -->
  <g transform="translate(36, 118)">
    <text x="0" y="-8" font-family="'JetBrains Mono', Consolas, monospace" font-size="14" font-weight="500" fill="{accent_gold}" letter-spacing="0.5">&gt; whoami --portfolio</text>
    <text x="0" y="44" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif" font-size="46" font-weight="800" fill="{text_primary}" letter-spacing="-1">mudoker</text>
    <text x="220" y="44" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif" font-size="20" font-weight="400" fill="{text_muted}">/</text>
    <text x="238" y="42" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif" font-size="20" font-weight="500" fill="{text_secondary}">software &amp; systems engineer</text>

    <text x="0" y="82" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="14" font-weight="400" fill="{text_secondary}">
      Engineering resilient backends, keyboard-first TUIs, and practical AI.
    </text>
  </g>

  <!-- Bottom Fast Tags Bar (Responsive Spacing) -->
  <g transform="translate(36, 268)">
    <rect x="0" y="0" width="120" height="28" rx="6" fill="{badge_bg}" stroke="{badge_border}" stroke-opacity="{badge_border_op}" stroke-width="1"/>
    <circle cx="14" cy="14" r="3" fill="{accent_gold}"/>
    <text x="26" y="18" font-family="'JetBrains Mono', Consolas, monospace" font-size="11" font-weight="600" fill="{text_primary}">GO &amp; TUI</text>

    <rect x="132" y="0" width="160" height="28" rx="6" fill="{badge_bg}" stroke="{badge_border}" stroke-opacity="{badge_border_op}" stroke-width="1"/>
    <circle cx="146" cy="14" r="3" fill="{accent_stone}"/>
    <text x="158" y="18" font-family="'JetBrains Mono', Consolas, monospace" font-size="11" font-weight="600" fill="{text_primary}">BACKEND SYSTEMS</text>

    <rect x="304" y="0" width="154" height="28" rx="6" fill="{badge_bg}" stroke="{badge_border}" stroke-opacity="{badge_border_op}" stroke-width="1"/>
    <circle cx="318" cy="14" r="3" fill="{accent_bronze}"/>
    <text x="330" y="18" font-family="'JetBrains Mono', Consolas, monospace" font-size="11" font-weight="600" fill="{text_primary}">APPLIED AI LIVE</text>

    <rect x="470" y="0" width="134" height="28" rx="6" fill="{badge_bg}" stroke="{badge_border}" stroke-opacity="{badge_border_op}" stroke-width="1"/>
    <circle cx="484" cy="14" r="3" fill="{accent_peak}"/>
    <text x="496" y="18" font-family="'JetBrains Mono', Consolas, monospace" font-size="11" font-weight="600" fill="{text_primary}">LINUX KERNEL</text>
  </g>
</svg>'''
    ET.fromstring(svg)
    return svg


# =========================================================================
# 2. LIVE ACTIVITY & CONSISTENCY (ZERO DUPLICATION WITH TELEMETRY)
# =========================================================================

def generate_overview_activity(metrics, is_dark=True):
    bg_color = "#000000" if is_dark else "#faf9f6"
    outer_border = "#ffffff" if is_dark else "#dcd8ce"
    outer_border_op = "0.14" if is_dark else "1"
    card_bg = "#08080a" if is_dark else "#ffffff"
    card_border = "#ffffff" if is_dark else "#e6e2d8"
    card_border_op = "0.085" if is_dark else "1"
    tile_bg = "#111114" if is_dark else "#f3f1ec"
    grid_color = "#ffffff" if is_dark else "#e8e5dc"
    grid_op = "0.08" if is_dark else "1"
    track_fill = "#16161a" if is_dark else "#e8e5dc"
    text_primary = "#f5f4f0" if is_dark else "#141413"
    text_secondary = "#a8a69e" if is_dark else "#57554f"
    text_muted = "#84837e"
    accent_gold = "#d8c39e" if is_dark else "#9a7e4f"
    accent_stone = "#a8a69e" if is_dark else "#6e6d68"
    accent_bronze = "#8c7a5b" if is_dark else "#7c6848"
    accent_slate = "#6e6d68" if is_dark else "#a8a69e"
    accent_peak = "#d46a5a" if is_dark else "#c25747"
    pill_bg = "#121215" if is_dark else "#f3f1ec"
    pill_border = "#ffffff" if is_dark else "#d6d1c4"
    pill_border_op = "0.12" if is_dark else "1"

    act = metrics['overview']['activity']
    current_streak = act['current_streak']
    longest_streak = act['longest_streak']
    streak_record_pct = act['streak_record_pct']
    active_days = act['active_days']
    total_days = act['total_days']
    active_pct = act['active_pct']
    peak_day_count = act['peak_day_count']
    peak_day_date = act['peak_day_date']
    best_week_count = act['best_week_count']
    best_week_date = act['best_week_date']
    synced_date = act['synced_date']
    weekday_share_pct = act['weekday_share_pct']
    weekdays = act['weekdays']
    max_w_count = act['max_w_count']
    peak_w_day = act['peak_w_day']
    peak_w_pct = act['peak_w_pct']
    active_weeks = act['active_weeks']
    total_weeks = act['total_weeks']
    session_tiers = act['session_tiers']

    # Streak Ring Math
    ring_cx, ring_cy, ring_r = 76, 112, 37
    circumference = 2 * math.pi * ring_r
    progress = min(1.0, current_streak / max(longest_streak, 1)) if current_streak > 0 else 0.0
    dashoffset = circumference * (1.0 - progress)

    streak_dot_color = accent_gold if current_streak > 0 else text_muted
    if current_streak == 0:
        streak_pill_text = "IDLE TODAY"
    elif current_streak >= longest_streak and longest_streak > 0:
        streak_pill_text = "NEW RECORD"
    else:
        streak_pill_text = f"{streak_record_pct}% OF RECORD"
    streak_sub_text = "STREAK" if current_streak > 0 else "IDLE"
    streak_arc_svg = ""
    if current_streak > 0:
        streak_arc_svg = (
            f'<circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{accent_gold}" '
            f'stroke-width="6" stroke-linecap="round" '
            f'stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dashoffset:.2f}" '
            f'transform="rotate(-90 {ring_cx} {ring_cy})"/>'
        )

    # 7-Axis Heptagonal Weekly Rhythm Radar Chart (Champagne Gold + Terracotta Peak + Today Ring)
    rcx, rcy, r_max, r_lbl = 87, 112, 29, 44
    radar_rings_svg = ""
    for frac in (0.33, 0.66, 1.0):
        pts = []
        for i in range(7):
            theta = -math.pi / 2 + i * (2 * math.pi / 7)
            px = rcx + r_max * frac * math.cos(theta)
            py = rcy + r_max * frac * math.sin(theta)
            pts.append(f"{px:.1f},{py:.1f}")
        radar_rings_svg += f'<polygon points="{" ".join(pts)}" fill="none" stroke="{grid_color}" stroke-opacity="{grid_op}" stroke-width="0.9"/>\n'

    radar_spokes_svg = ""
    radar_labels_svg = ""
    data_pts = []
    radar_dots_svg = ""
    for i, w in enumerate(weekdays):
        theta = -math.pi / 2 + i * (2 * math.pi / 7)
        ox = rcx + r_max * math.cos(theta)
        oy = rcy + r_max * math.sin(theta)
        radar_spokes_svg += f'<line x1="{rcx}" y1="{rcy}" x2="{ox:.1f}" y2="{oy:.1f}" stroke="{grid_color}" stroke-opacity="{grid_op}" stroke-width="0.8"/>\n'

        ratio = max(0.08, w['count'] / max_w_count)
        dx = rcx + r_max * ratio * math.cos(theta)
        dy = rcy + r_max * ratio * math.sin(theta)
        data_pts.append(f"{dx:.1f},{dy:.1f}")

        if w['is_peak'] and w['is_today']:
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="5.6" fill="none" stroke="{text_primary}" stroke-width="1.4"/>\n'
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.2" fill="{accent_peak}"/>\n'
        elif w['is_peak']:
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="5.5" fill="none" stroke="{accent_peak}" stroke-width="1.1" stroke-opacity="0.7"/>\n'
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.2" fill="{accent_peak}"/>\n'
        elif w['is_today']:
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.2" fill="{card_bg}" stroke="{text_primary}" stroke-width="1.5"/>\n'
        else:
            radar_dots_svg += f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="2.4" fill="{accent_gold}"/>\n'

        lx = rcx + r_lbl * math.cos(theta)
        ly = rcy + r_lbl * math.sin(theta) + 3.0
        lbl_color = accent_peak if w['is_peak'] else (text_primary if w['is_today'] else text_secondary)
        radar_labels_svg += f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.2" font-weight="700" fill="{lbl_color}">{w["name"]}</text>\n'
        if w['is_today']:
            radar_labels_svg += f'<line x1="{lx - 5:.1f}" y1="{ly + 2.5:.1f}" x2="{lx + 5:.1f}" y2="{ly + 2.5:.1f}" stroke="{text_primary}" stroke-width="1.2" stroke-linecap="round"/>\n'

    radar_poly_svg = (
        f'<polygon points="{" ".join(data_pts)}" fill="{accent_gold}" '
        f'fill-opacity="{"0.18" if is_dark else "0.16"}" '
        f'stroke="{accent_gold}" stroke-width="1.8" stroke-linejoin="round"/>'
    )

    # Session Depth Horizontal Meters (4-step progression: Slate -> Bronze -> Champagne -> Terracotta)
    tier_colors = [accent_slate, accent_bronze, accent_gold, accent_peak]
    tier_rows_svg = ""
    row_ys = [69, 87, 105, 123]
    bar_x = 276
    bar_max_w = 86
    for idx_t, t in enumerate(session_tiers):
        ry = row_ys[idx_t]
        tcol = tier_colors[idx_t]
        fw = (t['pct'] / 100.0) * bar_max_w if t['pct'] > 0 else 0
        tier_rows_svg += f'''
    <circle cx="183" cy="{ry + 3.5:.2f}" r="2.6" fill="{tcol}"/>
    <text x="191" y="{ry + 6.8:.1f}" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="9.5" font-weight="600" fill="{text_primary}">{t['name']}</text>
    <text x="236" y="{ry + 6.6:.1f}" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="{text_muted}">{t['range']}</text>
    <rect x="{bar_x}" y="{ry}" width="{bar_max_w}" height="7" rx="3.5" fill="{track_fill}"/>
    {f'<rect x="{bar_x}" y="{ry}" width="{max(3.5, fw):.1f}" height="7" rx="3.5" fill="{tcol}"/>' if fw > 0 else ''}
    <text x="428" y="{ry + 6.6:.1f}" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="600" fill="{text_secondary}">{t['count']}d &#183; {t['pct']}%</text>'''

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 246" width="100%" height="100%">
  <defs>
    <radialGradient id="streak_glow_{'dark' if is_dark else 'light'}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{accent_gold}" stop-opacity="{'0.18' if is_dark else '0.12'}"/>
      <stop offset="100%" stop-color="{accent_gold}" stop-opacity="0.0"/>
    </radialGradient>
  </defs>

  <rect width="958" height="244" x="1" y="1" rx="14" fill="{bg_color}" stroke="{outer_border}" stroke-opacity="{outer_border_op}" stroke-width="1.2"/>

  <!-- Outer Header -->
  <text x="24" y="26" font-family="'JetBrains Mono', Consolas, monospace" font-size="10.5" font-weight="600" fill="{accent_gold}" letter-spacing="1">LIVE ACTIVITY &amp; CONSISTENCY</text>
  <text x="248" y="26" font-family="'JetBrains Mono', Consolas, monospace" font-size="10" fill="{text_muted}">// STREAK RECORDS &amp; WEEKLY RHYTHM</text>

  <circle cx="934" cy="22" r="3.5" fill="{accent_gold}"/>
  <text x="924" y="25.5" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="600" fill="{accent_gold}">SYNCED {synced_date}</text>

  <!-- Left Panel: Contribution Streaks & Records -->
  <g transform="translate(24, 44)">
    <rect width="450" height="184" rx="8" fill="{card_bg}" stroke="{card_border}" stroke-opacity="{card_border_op}" stroke-width="1"/>

    <text x="18" y="23" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="12.5" font-weight="700" fill="{text_primary}">Contribution Streaks &amp; Records</text>
    <text x="18" y="38" font-family="'JetBrains Mono', monospace" font-size="9" fill="{text_secondary}">ROLLING 12-MONTH MILESTONES // LIVE CALENDAR</text>

    <!-- Status Pill (Record Progress — no duplication with ring text) -->
    <g transform="translate(306, 12)">
      <rect width="128" height="22" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
      <circle cx="11" cy="11" r="2.6" fill="{streak_dot_color}"/>
      <text x="20" y="14.5" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="600" fill="{text_primary}">{streak_pill_text}</text>
    </g>

    <!-- Circular Streak Progress Ring -->
    <circle cx="{ring_cx}" cy="{ring_cy}" r="47" fill="url(#streak_glow_{'dark' if is_dark else 'light'})"/>
    <circle cx="{ring_cx}" cy="{ring_cy}" r="45" fill="none" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="0.9" stroke-dasharray="3 4"/>
    <circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{track_fill}" stroke-width="6"/>
    {streak_arc_svg}
    <text x="{ring_cx}" y="{ring_cy + 2}" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="21" font-weight="800" fill="{text_primary}">{current_streak}d</text>
    <text x="{ring_cx}" y="{ring_cy + 17}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="600" fill="{accent_gold if current_streak > 0 else text_muted}" letter-spacing="0.8">{streak_sub_text}</text>

    <!-- 2x2 Live Milestone Grid -->
    <g transform="translate(140, 56)">
      <rect width="140" height="52" rx="5" fill="{tile_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="0.9"/>
      <text x="10" y="15" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">BEST STREAK</text>
      <text x="10" y="33" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="15.5" font-weight="800" fill="{accent_gold}">{longest_streak} days</text>
      <text x="10" y="46" font-family="'JetBrains Mono', monospace" font-size="8.3" fill="{text_muted}">12-MONTH RECORD</text>
    </g>

    <g transform="translate(292, 56)">
      <rect width="140" height="52" rx="5" fill="{tile_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="0.9"/>
      <text x="10" y="15" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">ACTIVE DAYS</text>
      <text x="10" y="33" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="15.5" font-weight="800" fill="{text_primary}">{active_days} / {total_days}</text>
      <text x="10" y="46" font-family="'JetBrains Mono', monospace" font-size="8.3" fill="{text_muted}">{active_pct}% OF YEAR</text>
    </g>

    <g transform="translate(140, 116)">
      <rect width="140" height="52" rx="5" fill="{tile_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="0.9"/>
      <text x="10" y="15" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">SINGLE-DAY PEAK</text>
      <text x="10" y="33" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="15.5" font-weight="800" fill="{accent_peak}">{peak_day_count}</text>
      <text x="10" y="46" font-family="'JetBrains Mono', monospace" font-size="8.3" fill="{text_muted}">RECORD ON {peak_day_date}</text>
    </g>

    <g transform="translate(292, 116)">
      <rect width="140" height="52" rx="5" fill="{tile_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="0.9"/>
      <text x="10" y="15" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">BEST WEEK</text>
      <text x="10" y="33" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="15.5" font-weight="800" fill="{accent_stone}">{best_week_count}</text>
      <text x="10" y="46" font-family="'JetBrains Mono', monospace" font-size="8.3" fill="{text_muted}">WEEK OF {best_week_date}</text>
    </g>
  </g>

  <!-- Right Panel: Weekly Rhythm & Depth (7-Axis Radar + Session Depth Meters) -->
  <g transform="translate(492, 44)">
    <rect width="444" height="184" rx="8" fill="{card_bg}" stroke="{card_border}" stroke-opacity="{card_border_op}" stroke-width="1"/>

    <text x="18" y="23" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="12.5" font-weight="700" fill="{text_primary}">Weekly Rhythm &amp; Depth</text>
    <text x="18" y="38" font-family="'JetBrains Mono', monospace" font-size="9" fill="{text_secondary}">12-MONTH WEEKDAY SHARE // SESSION INTENSITY</text>

    <!-- Peak Day Pill -->
    <g transform="translate(284, 12)">
      <rect width="144" height="22" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
      <circle cx="11" cy="11" r="2.6" fill="{accent_peak}"/>
      <text x="20" y="14.5" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="600" fill="{text_primary}">PEAK DAY &#183; {peak_w_day} {peak_w_pct}%</text>
    </g>

    <!-- Left Sub-Column: 7-Axis Heptagonal Radar Chart -->
    <text x="18" y="58" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">BY WEEKDAY</text>
    <text x="156" y="58" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.2" font-weight="500" fill="{text_muted}">12M SHARE</text>
    {radar_rings_svg}
    {radar_spokes_svg}
    {radar_poly_svg}
    {radar_dots_svg}
    {radar_labels_svg}
    <circle cx="50" cy="168" r="2.6" fill="{accent_peak}"/>
    <text x="56" y="170.8" font-family="'JetBrains Mono', monospace" font-size="7.8" font-weight="600" fill="{text_muted}">PEAK</text>
    <circle cx="96" cy="168" r="2.6" fill="{card_bg}" stroke="{text_primary}" stroke-width="1.4"/>
    <text x="102" y="170.8" font-family="'JetBrains Mono', monospace" font-size="7.8" font-weight="600" fill="{text_muted}">TODAY</text>

    <!-- Subtle Vertical Separator -->
    <line x1="168" y1="54" x2="168" y2="172" stroke="{grid_color}" stroke-opacity="{grid_op}" stroke-width="1" stroke-dasharray="3 3"/>

    <!-- Right Sub-Column: Session Depth Horizontal Meters -->
    <text x="180" y="58" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="600" fill="{text_secondary}" letter-spacing="0.3">SESSION DEPTH</text>
    <text x="428" y="58" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.2" font-weight="500" fill="{text_muted}">BY ACTIVE DAY</text>
    {tier_rows_svg}

    <!-- Bottom 2 Symmetric Chips -->
    <g transform="translate(180, 148)">
      <rect x="0" y="0" width="120" height="24" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
      <text x="60" y="15.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="600" fill="{text_secondary}">WEEKDAYS &#183; {weekday_share_pct}%</text>

      <rect x="128" y="0" width="120" height="24" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
      <text x="188" y="15.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="600" fill="{text_secondary}">ACTIVE WKS &#183; {active_weeks}/{total_weeks}</text>
    </g>
  </g>
</svg>'''
    ET.fromstring(svg)
    return svg


# =========================================================================
# 3. ENGINEERING TELEMETRY (REAL-TIME DATA-DRIVEN // RESPONSIVE // ELLIPSIS)
# =========================================================================

def generate_telemetry(metrics, is_dark=True):
    bg_color = '#000000' if is_dark else '#faf9f6'
    outer_border = '#ffffff' if is_dark else '#dcd8ce'
    outer_border_op = '0.14' if is_dark else '1'
    grid_color = '#ffffff' if is_dark else '#e8e5dc'
    grid_op = '0.08' if is_dark else '1'
    card_bg = '#08080a' if is_dark else '#ffffff'
    card_border = '#ffffff' if is_dark else '#e6e2d8'
    card_border_op = '0.085' if is_dark else '1'
    track_fill = '#121215' if is_dark else '#f3f1ec'
    text_primary = '#f5f4f0' if is_dark else '#141413'
    text_secondary = '#a8a69e' if is_dark else '#57554f'
    text_muted = '#84837e'
    accent_gold = '#d8c39e' if is_dark else '#9a7e4f'
    accent_stone = '#a8a69e' if is_dark else '#6e6d68'
    accent_peak = '#d46a5a' if is_dark else '#c25747'
    pill_bg = '#121215' if is_dark else '#f3f1ec'
    pill_border = '#ffffff' if is_dark else '#d6d1c4'
    pill_border_op = '0.12' if is_dark else '1'
    zero_stub = '#26262b' if is_dark else '#dcd8ce'

    tel = metrics['telemetry']
    months = tel['months']
    m_vals = tel['m_vals']
    rolling_avg = tel['rolling_avg']
    total_annual = tel['total_annual']
    avg_monthly = tel['avg_monthly']
    peak_val = tel['peak_val']
    peak_month = tel['peak_month']
    peak_idx = tel['peak_idx']
    scale_max = tel['scale_max']
    y_ticks = tel['y_ticks']
    pie_slices = tel['pie_slices']
    weekdays = tel['weekdays']
    peak_w_day = tel['peak_w_day']
    peak_w_pct = tel['peak_w_pct']

    # 1. Line Chart Plot
    plot_x = 72
    plot_w = 432
    plot_y = 115
    plot_h = 160
    base_y = 275

    coords = []
    for i, v in enumerate(m_vals):
        x = plot_x + (i / 11) * plot_w
        y = base_y - (v / scale_max) * plot_h
        coords.append((x, y))

    path_line = f'M {coords[0][0]:.1f} {coords[0][1]:.1f}'
    for x, y in coords[1:]:
        path_line += f' L {x:.1f} {y:.1f}'

    path_area = path_line + f' L {coords[-1][0]:.1f} {base_y} L {coords[0][0]:.1f} {base_y} Z'

    avg_coords = []
    for i, v in enumerate(rolling_avg):
        x = plot_x + (i / 11) * plot_w
        y = base_y - (v / scale_max) * plot_h
        avg_coords.append((x, y))
    path_avg = f'M {avg_coords[0][0]:.1f} {avg_coords[0][1]:.1f}'
    for x, y in avg_coords[1:]:
        path_avg += f' L {x:.1f} {y:.1f}'

    px, py = coords[peak_idx]
    badge_x = max(plot_x + 10, min(plot_x + plot_w - 76, px - 38))
    badge_y = max(60, py - 28)

    grid_lines = ''
    for yt in y_ticks:
        gy = base_y - (yt / scale_max) * plot_h
        grid_lines += f'<line x1="{plot_x}" y1="{gy:.1f}" x2="{plot_x + plot_w}" y2="{gy:.1f}" stroke="{grid_color}" stroke-opacity="{grid_op}" stroke-width="0.8" stroke-dasharray="3 3"/>\n'
        grid_lines += f'<text x="{plot_x - 8}" y="{gy + 3.5:.1f}" text-anchor="end" font-family="\'JetBrains Mono\', monospace" font-size="8.5" fill="{text_muted}">{yt}</text>\n'

    x_labels = ''
    for i, m in enumerate(months):
        x = coords[i][0]
        x_labels += f'<text x="{x:.1f}" y="{base_y + 16}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8" fill="{text_secondary}">{m}</text>\n'

    dots = ''
    for i, (x, y) in enumerate(coords):
        if i == peak_idx:
            dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{accent_peak}" stroke="{card_bg}" stroke-width="2"/>\n'
            dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="none" stroke="{accent_peak}" stroke-width="1.2" stroke-opacity="0.65"/>\n'
        else:
            dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{accent_gold}"/>\n'

    # 2. Pie Chart (5-Step Obsidian & Champagne Gold Luxury Series)
    pie_palette = (
        ['#d8c39e', '#a8a69e', '#8c7a5b', '#d46a5a', '#6e6d68', '#3a3936']
        if is_dark
        else ['#9a7e4f', '#6e6d68', '#7c6848', '#c25747', '#a8a69e', '#c9c5bc']
    )
    cx_pie = 604
    cy_pie = 134
    r_pie = 38
    current_angle = 0
    pie_paths = ''
    sep_color = card_bg

    for idx, sl in enumerate(pie_slices):
        pct = sl['pct']
        color = pie_palette[idx % len(pie_palette)]
        deg = pct * 3.6
        if deg > 0:
            start_rad = math.radians(current_angle - 90)
            end_rad = math.radians(current_angle + deg - 90)
            x1 = cx_pie + r_pie * math.cos(start_rad)
            y1 = cy_pie + r_pie * math.sin(start_rad)
            x2 = cx_pie + r_pie * math.cos(end_rad)
            y2 = cy_pie + r_pie * math.sin(end_rad)
            large_arc = 1 if deg > 180 else 0
            d = f'M {cx_pie} {cy_pie} L {x1:.2f} {y1:.2f} A {r_pie} {r_pie} 0 {large_arc} 1 {x2:.2f} {y2:.2f} Z'
            pie_paths += f'<path d="{d}" fill="{color}" stroke="{sep_color}" stroke-width="2"/>\n'
        current_angle += deg

    # 2-column balanced legend with high-contrast percentage labels
    pie_legend = ''
    col1_x = 662
    col2_x = 794
    y_starts = [106, 130, 154]

    for idx, sl in enumerate(pie_slices):
        col_x = col1_x if idx < 3 else col2_x
        row_y = y_starts[idx % 3]
        color = pie_palette[idx % len(pie_palette)]
        pct_color = '#e6e4de' if is_dark else '#57554f'
        label = sl['name']
        pct = sl['pct']
        pie_legend += f'''
        <g transform="translate({col_x}, {row_y})">
          <rect x="0" y="0" width="7" height="7" rx="2" fill="{color}"/>
          <text x="13" y="7.5" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="9.5" font-weight="600" fill="{text_primary}">{label}</text>
          <text x="115" y="7.5" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="700" fill="{pct_color}">{pct}%</text>
        </g>
        '''

    # 3. 14-Day Velocity Cadence Bar Chart (Champagne Gold bars, Terracotta peak)
    days_14 = tel['days_14']
    avg_14 = tel['avg_14']
    consistency_14 = tel['consistency_14']
    max_c = max([d['count'] for d in days_14] + [1])

    bar_start_x = 560
    bar_slot_w = 358.0 / 14.0
    bar_w = 14
    bar_offset = (bar_slot_w - bar_w) / 2
    base_y = 330
    max_h = 52

    chart_bars = ""
    for i, d in enumerate(days_14):
        bx = bar_start_x + i * bar_slot_w + bar_offset
        bh = (d['count'] / max_c) * max_h if d['count'] > 0 else 3
        by = base_y - bh
        color = accent_peak if d['is_peak'] else (accent_gold if d['count'] > 0 else zero_stub)
        tcolor = accent_peak if d['is_peak'] else text_primary

        chart_bars += f'<rect x="{bx:.1f}" y="{base_y - max_h}" width="{bar_w}" height="{max_h}" rx="2.5" fill="{track_fill}"/>\n'
        chart_bars += f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="2.5" fill="{color}"/>\n'
        if d['count'] > 0:
            chart_bars += f'<text x="{bx + bar_w/2:.1f}" y="{by - 4:.1f}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="7.5" font-weight="600" fill="{tcolor}">{d["count"]}</text>\n'
        chart_bars += f'<text x="{bx + bar_w/2:.1f}" y="{base_y + 13}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="7.5" font-weight="500" fill="{text_secondary}">{d["date"]}</text>\n'

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 380" width="100%" height="100%">
  <defs>
    <linearGradient id="line_area_{'dark' if is_dark else 'light'}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{accent_gold}" stop-opacity="{'0.24' if is_dark else '0.18'}"/>
      <stop offset="100%" stop-color="{accent_gold}" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <rect width="958" height="378" x="1" y="1" rx="14" fill="{bg_color}" stroke="{outer_border}" stroke-opacity="{outer_border_op}" stroke-width="1.2"/>

  <!-- Top Header -->
  <text x="24" y="25" font-family="'JetBrains Mono', Consolas, monospace" font-size="10" font-weight="600" fill="{accent_gold}" letter-spacing="1">ENGINEERING TELEMETRY &amp; METRICS</text>
  <text x="285" y="25" font-family="'JetBrains Mono', Consolas, monospace" font-size="10" fill="{text_muted}">// THROUGHPUT VELOCITY &amp; STACK COMPOSITION</text>

  <circle cx="934" cy="21" r="3.5" fill="{accent_gold}"/>
  <text x="924" y="24" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="600" fill="{accent_gold}">LIVE TELEMETRY</text>

  <!-- Left: Line Chart Panel (Bounded x=24..524) -->
  <rect x="24" y="44" width="500" height="316" rx="8" fill="{card_bg}" stroke="{card_border}" stroke-opacity="{card_border_op}" stroke-width="1"/>
  <text x="42" y="68" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="13" font-weight="700" fill="{text_primary}">Commit Velocity &amp; Cadence Trajectory</text>
  <text x="42" y="83" font-family="'JetBrains Mono', monospace" font-size="9" fill="{text_secondary}">12-MONTH ACTIVITY // +{total_annual:,} COMMITS // {peak_val} PEAK</text>

  <!-- Line Chart Badge -->
  <g transform="translate(372, 54)">
    <rect width="108" height="22" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
    <circle cx="12" cy="11" r="3" fill="{accent_gold}"/>
    <text x="22" y="14.5" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="600" fill="{text_primary}">{avg_monthly} AVG / MO</text>
  </g>

  <!-- Plot Area -->
  {grid_lines}
  <path d="{path_area}" fill="url(#line_area_{'dark' if is_dark else 'light'})"/>
  <path d="{path_avg}" fill="none" stroke="{accent_stone}" stroke-width="1.2" stroke-dasharray="4 4" stroke-opacity="0.75"/>
  <path d="{path_line}" fill="none" stroke="{accent_gold}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  {dots}
  {x_labels}

  <!-- Peak callout badge -->
  <g transform="translate({badge_x:.1f}, {badge_y:.1f})">
    <rect width="76" height="20" rx="4" fill="{bg_color}" stroke="{accent_peak}" stroke-width="1"/>
    <text x="38" y="13.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="700" fill="{accent_peak}">{peak_month} PEAK {peak_val}</text>
  </g>

  <!-- Legend bottom -->
  <g transform="translate(44, 336)">
    <line x1="0" y1="6" x2="16" y2="6" stroke="{accent_gold}" stroke-width="2"/>
    <circle cx="8" cy="6" r="2" fill="{accent_gold}"/>
    <text x="22" y="9.5" font-family="'JetBrains Mono', monospace" font-size="8" fill="{text_secondary}">Monthly Volume</text>

    <line x1="130" y1="6" x2="146" y2="6" stroke="{accent_stone}" stroke-width="1.2" stroke-dasharray="3 3"/>
    <text x="152" y="9.5" font-family="'JetBrains Mono', monospace" font-size="8" fill="{text_secondary}">Rolling Average</text>
  </g>

  <!-- Right: Top - Pie Chart Panel (Bounded x=542..936) -->
  <rect x="542" y="44" width="394" height="150" rx="8" fill="{card_bg}" stroke="{card_border}" stroke-opacity="{card_border_op}" stroke-width="1"/>
  <text x="558" y="66" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="12.5" font-weight="700" fill="{text_primary}">Language Composition</text>
  <text x="558" y="80" font-family="'JetBrains Mono', monospace" font-size="8.5" fill="{text_secondary}">PUBLIC &amp; PRIVATE CODEBASES // REALTIME COMPUTED</text>

  <!-- Pie Chart -->
  {pie_paths}
  {pie_legend}

  <!-- Right: Bottom - 14-Day Velocity Cadence Panel (Bounded x=542..936) -->
  <rect x="542" y="210" width="394" height="150" rx="8" fill="{card_bg}" stroke="{card_border}" stroke-opacity="{card_border_op}" stroke-width="1"/>
  <text x="558" y="234" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="12.5" font-weight="700" fill="{text_primary}">14-Day Velocity Cadence</text>
  <text x="558" y="248" font-family="'JetBrains Mono', monospace" font-size="9" fill="{text_secondary}">DAILY SPRINT OUTPUT // RECENT VELOCITY</text>

  <!-- Badge -->
  <g transform="translate(772, 222)">
    <rect width="72" height="20" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
    <circle cx="10" cy="10" r="2.5" fill="{accent_gold}"/>
    <text x="18" y="13.5" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="600" fill="{text_primary}">{avg_14} / DAY</text>

    <rect x="78" y="0" width="74" height="20" rx="4" fill="{pill_bg}" stroke="{pill_border}" stroke-opacity="{pill_border_op}" stroke-width="1"/>
    <circle cx="88" cy="10" r="2.5" fill="{accent_stone}"/>
    <text x="96" y="13.5" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="600" fill="{text_primary}">{consistency_14}% ACTIVE</text>
  </g>

  <!-- 14-Day Velocity Bars -->
  {chart_bars}
</svg>'''
    ET.fromstring(svg)
    return svg


# =========================================================================
# 4. CLICKABLE DARK/LIGHT BADGE BUTTONS (CONTACT & TOP BAR)
# =========================================================================

def _build_split_badge_svg(icon_key, label, value, accent_dark, accent_light, left_w, right_w, is_dark=True):
    total_w = left_w + right_w
    h = 34
    rx = 7
    clip_id = f"clip_{icon_key}_{'dark' if is_dark else 'light'}"
    bg_right = "#08080a" if is_dark else "#ffffff"
    bg_left = "#121215" if is_dark else "#f3f1ec"
    border = "#ffffff" if is_dark else "#d6d1c4"
    border_op = "0.14" if is_dark else "1"
    divider = "#ffffff" if is_dark else "#e6e2d8"
    divider_op = "0.10" if is_dark else "1"
    label_color = "#f5f4f0" if is_dark else "#141413"
    value_color = "#a8a69e" if is_dark else "#57554f"
    accent = accent_dark if is_dark else accent_light
    inner = ICONS[icon_key]

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {h}" width="{total_w}" height="{h}">
  <defs>
    <clipPath id="{clip_id}">
      <rect x="0.75" y="0.75" width="{total_w - 1.5}" height="{h - 1.5}" rx="{rx}"/>
    </clipPath>
  </defs>
  <g clip-path="url(#{clip_id})">
    <rect x="0" y="0" width="{left_w}" height="{h}" fill="{bg_left}"/>
    <rect x="{left_w}" y="0" width="{right_w}" height="{h}" fill="{bg_right}"/>
    <line x1="{left_w}" y1="0" x2="{left_w}" y2="{h}" stroke="{divider}" stroke-opacity="{divider_op}" stroke-width="1"/>
  </g>
  <rect x="0.75" y="0.75" width="{total_w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="none" stroke="{border}" stroke-opacity="{border_op}" stroke-width="1.2"/>
  <g transform="translate(12, 10) scale(0.5833)" fill="none" stroke="{accent}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
    {inner}
  </g>
  <text x="33" y="21.5" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif" font-size="11.5" font-weight="600" fill="{label_color}">{label}</text>
  <text x="{left_w + right_w / 2:.1f}" y="21" text-anchor="middle" font-family="'JetBrains Mono', Consolas, monospace" font-size="10.5" font-weight="500" fill="{value_color}">{value}</text>
</svg>'''
    ET.fromstring(svg)
    return svg

def _build_pill_badge_svg(icon_key, label, accent_dark, accent_light, total_w, is_dark=True):
    h = 30
    rx = 6
    bg = "#08080a" if is_dark else "#ffffff"
    border = "#ffffff" if is_dark else "#d6d1c4"
    border_op = "0.14" if is_dark else "1"
    label_color = "#f5f4f0" if is_dark else "#141413"
    accent = accent_dark if is_dark else accent_light
    inner = ICONS[icon_key]

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {h}" width="{total_w}" height="{h}">
  <rect x="0.75" y="0.75" width="{total_w - 1.5}" height="{h - 1.5}" rx="{rx}" fill="{bg}" stroke="{border}" stroke-opacity="{border_op}" stroke-width="1.2"/>
  <g transform="translate(12, 8) scale(0.5833)" fill="none" stroke="{accent}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
    {inner}
  </g>
  <text x="33" y="19" font-family="-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif" font-size="11.5" font-weight="600" fill="{label_color}">{label}</text>
</svg>'''
    ET.fromstring(svg)
    return svg

def generate_badges(base_dir):
    badges_dir = os.path.join(base_dir, "assets", "badges")
    os.makedirs(badges_dir, exist_ok=True)

    contact_specs = [
        ("github", "github", "GitHub", "mudoker", "#d8c39e", "#9a7e4f", 92, 92),
        ("linkedin", "linkedin", "LinkedIn", "/in/mudoker", "#d8c39e", "#9a7e4f", 100, 114),
        ("email", "mail", "Email", "huuquoc7603@gmail.com", "#d8c39e", "#9a7e4f", 82, 186),
    ]
    pill_specs = [
        ("github", "github", "GitHub", "#d8c39e", "#9a7e4f", 94),
        ("linkedin", "linkedin", "LinkedIn", "#d8c39e", "#9a7e4f", 102),
        ("email", "mail", "Email", "#d8c39e", "#9a7e4f", 84),
    ]

    for slug, icon_key, label, value, acc_d, acc_l, lw, rw in contact_specs:
        for is_dark in (True, False):
            theme = "dark" if is_dark else "light"
            svg = _build_split_badge_svg(icon_key, label, value, acc_d, acc_l, lw, rw, is_dark)
            with open(os.path.join(badges_dir, f"contact-{slug}-{theme}.svg"), "w") as f:
                f.write(svg)

    for slug, icon_key, label, acc_d, acc_l, tw in pill_specs:
        for is_dark in (True, False):
            theme = "dark" if is_dark else "light"
            svg = _build_pill_badge_svg(icon_key, label, acc_d, acc_l, tw, is_dark)
            with open(os.path.join(badges_dir, f"pill-{slug}-{theme}.svg"), "w") as f:
                f.write(svg)


# ==========================================
# MAIN EXECUTION
# ==========================================

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
generate_icons(base_dir)
generate_badges(base_dir)

# Fetch live real-time GitHub data
live_raw = get_live_github_data(base_dir)
if not live_raw:
    raise RuntimeError("Failed to obtain live GitHub data and no cache found.")

metrics = parse_metrics(live_raw)

# 1. Hero banner
with open(f"{base_dir}/assets/hero-banner-dark.svg", "w") as f:
    f.write(generate_hero_banner(True))
with open(f"{base_dir}/assets/hero-banner-light.svg", "w") as f:
    f.write(generate_hero_banner(False))

# 2. Activity & Overview (Real-time // 14-day velocity + Work Allocation Scope)
with open(f"{base_dir}/assets/overview-activity-dark.svg", "w") as f:
    f.write(generate_overview_activity(metrics, True))
with open(f"{base_dir}/assets/overview-activity-light.svg", "w") as f:
    f.write(generate_overview_activity(metrics, False))

# 3. Engineering Telemetry (Real-time Line, Pie with NO repo names, and Weekday Bar)
with open(f"{base_dir}/assets/telemetry-dark.svg", "w") as f:
    f.write(generate_telemetry(metrics, True))
with open(f"{base_dir}/assets/telemetry-light.svg", "w") as f:
    f.write(generate_telemetry(metrics, False))

print("Successfully generated all responsive, non-overflowing real-time visual assets!")
