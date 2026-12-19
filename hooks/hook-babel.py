"""Package only the Babel locales used by the Chinese and English UI."""

from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files(
    "babel",
    includes=[
        "global.dat",
        "locale-data/root.dat",
        "locale-data/en.dat",
        "locale-data/en_US.dat",
        "locale-data/zh.dat",
        "locale-data/zh_Hans.dat",
        "locale-data/zh_Hans_CN.dat",
    ],
)

hiddenimports = [
    "babel.dates",
    "babel.localedata",
    "babel.plural",
    "babel.numbers",
]
