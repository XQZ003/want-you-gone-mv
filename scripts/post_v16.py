"""V16 picture finish: v14's, with the lyric layer at full strength everywhere.

v16 (W1, the user: "有部分字幕发灰看不清"): v11's K8 dimmed the bottom subtitle to a fifth wherever the set itself spells
the line (43.2-45.2, 48.3-55.4, 119.0-122.6). On a phone that reads as grey, unreadable type, so the dimming is gone.

v16 r4 (W12, the user on the 1080p review: "现在噪点过重，需要减轻一些"): the film grain at half its v13-v16 strength (compared
at 0.6 / 0.45 / 0.3 on four review frames, 1:1 and at 540p; 0.5 keeps the stock's texture on flat walls and sky).
"""
import post_v10
import post_v14

post_v10.SUB_DIM = []


class Post(post_v14.Post):
    grain_gain = 0.5
