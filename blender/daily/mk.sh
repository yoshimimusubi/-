# mk 日付 名前 "説明" 題名 "撮影の引数" < build() の中身
mk(){ { echo "\"\"\"$3\"\"\""; printf 'import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))\nfrom kit import *\n\n\ndef build():\n'; cat; printf '\n\nif __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "%s", "%s", %s)\n' "$2" "$4" "$5"; } > $1/$2.py; }
