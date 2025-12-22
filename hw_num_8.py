from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import urllib.parse
import json
import sys

# Попробуем явно настроить кодировку
if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Проверяем наличие requests
try:
    from requests import get, put
except ImportError:
    print("ОШИБКА: Не установлен модуль 'requests'")
    print("Установите его командой: pip install requests")
    sys.exit(1)


def run_server(handler_class=BaseHTTPRequestHandler):
    server_address = ('', 8000)
    httpd = HTTPServer(server_address, handler_class)

    # Выводим сообщение ДО запуска сервера
    print("=" * 50)
    print("Сервер запускается на http://localhost:8000")
    print("Если папка 'pdfs' не существует, она будет создана автоматически")
    print("Поместите файлы в папку 'pdfs' для загрузки на Яндекс.Диск")
    print("=" * 50)
    print("Для остановки сервера нажмите Ctrl+C")
    print("=" * 50)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен")
        httpd.server_close()


class HttpGetHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        """Отключаем стандартное логирование запросов"""
        pass

    @staticmethod
    def get_yandex_files(token):
        """Получает список файлов с Яндекс.Диска с обработкой пагинации"""
        all_files = []
        offset = 0
        limit = 100

        while True:
            try:
                response = get(
                    "https://cloud-api.yandex.net/v1/disk/resources/files",
                    headers={"Authorization": f"OAuth {token}"},
                    params={"offset": offset, "limit": limit}
                )
            except Exception as e:
                print(f"Ошибка подключения к Яндекс.Диску: {e}")
                return []

            if response.status_code != 200:
                print(f"Ошибка получения файлов: {response.status_code}")
                return []

            try:
                data = json.loads(response.text)
                files = data.get("items", [])
            except:
                print("Ошибка разбора ответа от Яндекс.Диска")
                return []

            for file_info in files:
                path = file_info.get("path", "")
                file_name = os.path.basename(path)
                if file_name:
                    all_files.append(file_name)

            if len(files) < limit:
                break

            offset += limit

        return all_files

    def do_GET(self):
        if not hasattr(self.server, 'yandex_token'):
            html = """
            <html>
                <head>
                    <meta charset="UTF-8">
                    <title>Введите токен Яндекс</title>
                </head>
                <body>
                    <h2>Введите ваш OAuth-токен Яндекс.Диска:</h2>
                    <form method="POST" action="/token">
                        <input type="text" name="token" size="50" placeholder="Введите токен...">
                        <input type="submit" value="Продолжить">
                    </form>
                    <p>Как получить токен: 
                    <a href="https://yandex.ru/dev/disk/poligon/" target="_blank">Инструкция</a>
                    </p>
                </body>
            </html>
            """
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode())
            return

        yandex_files = self.get_yandex_files(self.server.yandex_token)
        print(f"Найдено файлов на Яндекс.Диске: {len(yandex_files)}")

        if not os.path.exists("pdfs"):
            os.makedirs("pdfs")
            files_list = ["<li>Папка 'pdfs' создана. Добавьте файлы для загрузки.</li>"]
        else:
            local_files = os.listdir("pdfs")
            print(f"Локальных файлов: {len(local_files)}")
            if not local_files:
                files_list = ["<li>Нет файлов для загрузки. Добавьте файлы в папку 'pdfs'.</li>"]
            else:
                files_list = []
                for file_name in local_files:
                    is_uploaded = file_name in yandex_files
                    bg_color = "rgba(0, 200, 0, 0.25)" if is_uploaded else "transparent"
                    print(f"Файл '{file_name}' - загружен: {is_uploaded}")

                    file_html = f"""
                    <li id="file_{file_name}" style="background-color: {bg_color}; padding: 5px; margin: 2px; cursor: pointer;"
                        onclick="uploadFile('{file_name.replace("'", "\\'")}')">
                        {file_name} {'✓' if is_uploaded else '⬆'}
                    </li>
                    """
                    files_list.append(file_html)

        files_html = "\n".join(files_list)

        # Добавляем JavaScript для обработки кликов
        js_code = """
        <script>
        async function uploadFile(filename) {
            console.log('Попытка загрузки файла:', filename);
            const item = document.getElementById('file_' + filename);

            // Меняем стиль на время загрузки
            item.style.backgroundColor = 'rgba(255, 200, 0, 0.5)';
            item.innerHTML = filename + ' ⏳...';

            try {
                const response = await fetch('/upload', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'text/plain',
                    },
                    body: filename
                });

                if (response.ok) {
                    const result = await response.json();
                    console.log('Файл загружен:', result);
                    item.style.backgroundColor = 'rgba(0, 200, 0, 0.25)';
                    item.innerHTML = filename + ' ✓';
                    alert('Файл успешно загружен! Обновите страницу для полного списка.');
                } else {
                    const errorText = await response.text();
                    console.error('Ошибка загрузки:', errorText);
                    item.style.backgroundColor = 'rgba(255, 0, 0, 0.25)';
                    item.innerHTML = filename + ' ✗';
                    alert('Ошибка загрузки: ' + errorText);
                }
            } catch (error) {
                console.error('Ошибка:', error);
                item.style.backgroundColor = 'rgba(255, 0, 0, 0.25)';
                item.innerHTML = filename + ' ✗';
                alert('Ошибка сети: ' + error);
            }
        }
        </script>
        """

        html = f"""
        <html>
            <head>
                <meta charset="UTF-8">
                <title>Загрузчик на Яндекс.Диск</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    ul {{ list-style-type: none; padding: 0; }}
                    li {{ border: 1px solid #ccc; border-radius: 3px; }}
                    li:hover {{ background-color: #f0f0f0 !important; }}
                </style>
                {js_code}
            </head>
            <body>
                <h1>Загрузка файлов на Яндекс.Диск</h1>
                <p>Кликайте на файл для загрузки. Зеленым фоном отмечены уже загруженные файлы.</p>
                <p>Статус: <span id="status">Готово</span></p>
                <ul>{files_html}</ul>
                <p><a href="/token">Изменить токен</a> | <a href="/">Обновить список</a></p>
            </body>
        </html>
        """

        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode())

    def do_POST(self):
        print(f"\nПолучен POST запрос на {self.path}")

        if self.path == '/token':
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length).decode('utf-8')
                token = urllib.parse.parse_qs(post_data).get('token', [''])[0]
                if token:
                    self.server.yandex_token = token
                    print(f"Токен установлен: {token[:10]}...")

            self.send_response(303)
            self.send_header('Location', '/')
            self.end_headers()
            return

        elif self.path == '/upload':
            print("Запрос на загрузку файла")

            if not hasattr(self.server, 'yandex_token'):
                print("ОШИБКА: Токен не установлен")
                self.send_response(401)
                self.end_headers()
                self.wfile.write("Токен не установлен".encode())
                return

            content_length = int(self.headers.get('Content-Length'))
            file_name = self.rfile.read(content_length).decode("utf-8")
            print(f"Попытка загрузить файл: {file_name}")

            local_path = f"pdfs/{file_name}"

            if not os.path.exists(local_path):
                print(f"ОШИБКА: Файл не найден: {local_path}")
                self.send_response(404)
                self.end_headers()
                self.wfile.write(f"Файл {file_name} не найден".encode())
                return

            ya_path = f"Backup/{urllib.parse.quote(file_name)}"

            try:
                print(f"Запрос URL для загрузки на Яндекс.Диск...")
                response = get(
                    f"https://cloud-api.yandex.net/v1/disk/resources/upload?path={ya_path}",
                    headers={"Authorization": f"OAuth {self.server.yandex_token}"}
                )
                print(f"Ответ Яндекс.Диска: {response.status_code}")
            except Exception as e:
                print(f"Ошибка подключения: {e}")
                self.send_response(500)
                self.end_headers()
                return

            if response.status_code != 200:
                print(f"Ошибка получения URL для загрузки: {response.status_code}")
                print(f"Текст ответа: {response.text}")
                self.send_response(response.status_code)
                self.end_headers()
                return

            try:
                upload_url = json.loads(response.text)["href"]
                print(f"Начало загрузки файла {file_name} на URL: {upload_url[:50]}...")

                with open(local_path, 'rb') as file:
                    response = put(upload_url, files={'file': (file_name, file)})

                print(f"Статус загрузки: {response.status_code}")

                if response.status_code in [201, 202]:
                    print(f"✅ Файл {file_name} успешно загружен!")
                    self.send_response(200)
                    self.send_header("Content-type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "status": "success",
                        "file": file_name,
                        "message": "Файл загружен на Яндекс.Диск"
                    }).encode())
                else:
                    print(f"Ошибка загрузки: {response.status_code}")
                    print(f"Ответ сервера: {response.text}")
                    self.send_response(response.status_code)
                    self.end_headers()

            except Exception as error:
                print(f"Ошибка при загрузке: {error}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(error).encode())
        else:
            print(f"Неизвестный путь: {self.path}")
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    # Простая проверка
    print("Проверка запуска сервера...")

    # Проверяем Python версии
    if sys.version_info < (3, 6):
        print("Требуется Python 3.6 или выше")
        sys.exit(1)

    run_server(handler_class=HttpGetHandler)