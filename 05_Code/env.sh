# Kích hoạt môi trường độc lập cho DengueAlert (chỉ có hiệu lực trong terminal hiện tại).
# Không chỉnh sửa ~/.bashrc hay ảnh hưởng tới các công việc khác trên máy.
# Cách dùng (từ thư mục 05_Code/):  source env.sh

_DENGUE_CODE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

source "$HOME/venvs/dengue/bin/activate"
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$JAVA_HOME/bin:$PATH"
export DENGUE_DATA="$HOME/dengue_data"
export PYTHONPATH="$_DENGUE_CODE_DIR/src"
export TZ="UTC"

unset _DENGUE_CODE_DIR
