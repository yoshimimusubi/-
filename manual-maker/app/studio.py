"""棚・作業台・アニメの部品（static/studio/）を、1つのファイルにまとめる。

部品どうしは同じ名前の道具（$ や PEN など）を使うので、ほかの画面の部品とぶつからないように、ひとつの囲いに入れる。
絵のデータ（icons.js）と動画の書き出し（mp4-muxer.js）は大きいので、別のファイルのまま読みこむ。
"""
from pathlib import Path

DIR = Path(__file__).parent / "static" / "studio"
PARTS = ("engine", "themes", "pen", "cut", "film", "guide", "stage", "samples", "store", "ai", "movie", "desk", "home", "voice")


def bundle() -> str:
    body = "\n".join((DIR / f"{n}.js").read_text("utf-8") for n in PARTS)
    return f"""// app/static/studio/ の部品から、app/studio.py が作ったもの
/** HOST は、ほかの画面とのつなぎ役。画面の切りかえと、動画から作った手順書の中身を受けもつ */
const STUDIO = (HOST) => {{
{body}
return {{ begin, home, openId, openGuide, openMovie, leaveDoc, leaveMovie, dropJob, paperOf, Stage, Voice, get doc() {{ return D; }}, get film() {{ return filmOn; }}, get ready() {{ return mode !== 'wait'; }}, get mode() {{ return mode; }} }};
}};
"""
