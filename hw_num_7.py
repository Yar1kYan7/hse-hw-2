import csv
import os


def check_file_exists(file_path):
    if not os.path.exists(file_path):
        print(f"Ошибка: файл '{file_path}' не найден.")
        print("Убедитесь, что файл находится в той же папке, что и программа.")
        return False
    return True


def load_csv(file_path):

    data = []


    if not check_file_exists(file_path):
        return data

    try:
        with open(file_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                data.append(row)
        print(f"Загружено записей из файла '{file_path}': {len(data)}")
    except Exception as e:
        print(f"Ошибка при чтении файла: {e}")

    return data


def save_to_txt(descriptions, output_path):
    if not descriptions:
        print("Нет описаний для сохранения.")
        return

    try:
        with open(output_path, mode='w', encoding='utf-8') as file:
            for desc in descriptions:
                file.write(desc + '\n\n')


        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"Файл успешно сохранен: '{output_path}'")
            print(f"Размер файла: {file_size} байт")
            print(f"Сохранено описаний: {len(descriptions)}")
        else:
            print(f"Ошибка: файл '{output_path}' не был создан.")

    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")


def parse_data(record):
    name = record['name'].strip()
    sex = record['sex'].strip()
    age = record['age'].strip()
    device = record['device_type'].strip()
    browser = record['browser'].strip()
    bill = record['bill'].strip()
    region = record['region'].strip()

    if region == '' or region == '-':
        region = "не указан"

    return name, sex, age, device, browser, bill, region


def get_sex_word(sex):
    if sex == 'female':
        return 'женского', 'совершила'
    elif sex == 'male':
        return 'мужского', 'совершил'
    else:
        return 'неизвестного', 'совершил(а)'


def get_device_description(device):
    device_map = {
        'mobile': 'мобильного',
        'tablet': 'планшета',
        'desktop': 'десктопного',
        'laptop': 'ноутбука'
    }
    return device_map.get(device, device)


def generate_description(name, sex, age, device, browser, bill, region):
    sex_word1, sex_word2 = get_sex_word(sex)
    device_desc = get_device_description(device)

    description = (
        f"Пользователь {name} {sex_word1} пола, {age} лет "
        f"{sex_word2} покупку на {bill} у.е. с {device_desc} браузера {browser}. "
        f"Регион, из которого совершалась покупка: {region}."
    )

    return description


def main():
    input_file = 'web_clients_correct.csv'
    output_file = 'web_clients_descriptions.txt'

    print("=" * 60)
    print("Программа для генерации описаний покупателей")
    print("=" * 60)


    data = load_csv(input_file)
    if not data:
        print("Программа завершена.")
        return

    descriptions = []
    processed_count = 0
    error_count = 0


    print("\nОбработка данных...")
    for record in data:
        try:
            name, sex, age, device, browser, bill, region = parse_data(record)
            desc = generate_description(name, sex, age, device, browser, bill, region)
            descriptions.append(desc)
            processed_count += 1
        except Exception as e:
            print(f"Ошибка при обработке записи {record.get('name', 'Unknown')}: {e}")
            error_count += 1

    print(f"\nОбработка завершена:")
    print(f"  Успешно обработано: {processed_count}")
    print(f"  Ошибок при обработке: {error_count}")


    print("\nСохранение результатов...")
    save_to_txt(descriptions, output_file)

    print("\n" + "=" * 60)
    print("Программа успешно завершена!")
    print("=" * 60)


if __name__ == '__main__':
    main()

