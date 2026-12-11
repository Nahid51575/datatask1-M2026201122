# Həftə 1 Hesabatı — Mühit, Formatlar və Böyük Fayllar

**Tələbə ID:** M2026201122 (`2026201122`) · **Qrup:** M656a  
**Dataset:** `sales_2026201122.csv` — **1,085,118** data sətri (başlıqla 1,085,119), ölçü: **44.27 MB**  
**Kateqoriyalar:** `aptek`, `avto`, `idman`, `kitab`, `kosmetika`, `oyuncaq` · **Ümumi məbləğ:** `35,859,327.51`

## 1. Formatların Müqayisəsi (3 ölçmənin ortası)

| Format | Ölçü (MB) | Yazma (s) | Tam oxunma (s) | Yalnız `amount` (s) |
| --- | ---: | ---: | ---: | ---: |
| CSV (orijinal) | 44.27 | - | 0.0724 | 0.0952 |
| JSON Lines | 95.49 | 2.3518 | 4.3780 | 3.6156 |
| Parquet (snappy) | 8.39 | 0.3501 | 0.1768 | 0.0141 |
| Parquet (zstd) | 5.19 | 0.4791 | 0.0689 | 0.0177 |

**(a) Ən səmərəli format:** Mənim datamda ən səmərəli format **Parquet (zstd)** oldu. Disk ölçüsü **5.19 MB** olmaqla CSV-dən **8.5 dəfə**, JSON Lines-dan isə **18.4 dəfə** kiçikdir və tam oxunma müddəti ən sürətlidir (**0.0689 s**). Yalnız `amount` sütununun oxunmasında **Parquet (snappy)** cüzi irəlidədir (**0.0141 s** vs `0.0177 s`), lakin zstd 38% daha az yer tutur. JSON Lines-ın CSV-dən 2.16 dəfə böyük olmasının səbəbi hər sətirdə sütun adlarının (`"id"`, `"category"` və s.) təkrarlanmasıdır; Parquet isə sütunlu saxlama və sıxışdırma sayəsində həm kiçikdir, həm də sütun seçimi (column pruning) ilə yalnız `amount` sütununu JSONL-dən **204–256 dəfə** sürətli oxuyur.

## 2. Üç Aqreqasiya Üsulunun Müqayisəsi

| Üsul | Müddət (s) | Peak RAM (`tracemalloc`, MiB) | Ümumi məbləğ |
| --- | ---: | ---: | ---: |
| Python Generator | 10.4639 | 0.0729 | 35,859,327.51 |
| Pandas (`chunksize=100,000`) | 3.1295 | 7.1862 | 35,859,327.51 |
| DuckDB SQL | 0.3861 | 0.0087 | 35,859,327.51 |

Üç üsulun nəticəsi 2 onluq dəqiqliklə **tam eynidir**. Tam float müqayisəsində maksimal fərq Pandas ilə `1.82e-08`, DuckDB ilə `1.75e-08` təşkil edir ki, bu da IEEE-754 üzən nöqtəli ədədlərin fərqli ardıcıllıqla toplanmasından yaranan normal yuvarlaqlaşma fərqidir. DuckDB-nin `tracemalloc` göstəricisinin `0.0087 MiB` olması onun hesablamaları Python heap-indən kənarda (C++ mühərrikində) icra etməsi ilə bağlıdır.

## 3. Data Keyfiyyəti və CSV Quruluşu

**(b) `store` sütunundakı vergül və sütun sürüşməsi:** `"Bakı, Nərimanov"` dəyəri CSV-də RFC 4180 standartına uyğun olaraq cüt dırnaq içində (`"Bakı, Nərimanov"`) saxlanılıb. `csv.DictReader`, `pandas.read_csv` və DuckDB `read_csv` dırnaq içindəki vergülü sütun ayırıcısı kimi yox, mətnin tərkib hissəsi kimi oxuduğu üçün sütunlar sürüşməyib (sadə `split(",")` istifadə edilsəydi, sürüşmə baş verərdi).

**(c) Ədədə çevrilməyən sətirlər və təsiri:** `1,085,118` sətirdən **3,248 sətirdə** `amount` dəyəri onluq ayırıcı kimi nöqtə əvəzinə vergüllə yazıldığı üçün (`"14,25"`) birbaşa `float()` çevrilməsində `ValueError` verirdi. Bu sətirləri silmək əvəzinə vergülü nöqtə ilə əvəzləyərək (`replace(",", ".")`) düzgün `float` tipinə çevirdik (oxuna bilməyən sətir sayı: `0`). Həmin 3,248 sətrin ümumi məbləği **109,138.95** təşkil edir — bu, ümumi `35,859,327.51` məbləğinin **0.3044%**-idir (silinsəydi, nəticə `35,750,188.56` olub real göstəricidən `109,138.95` aşağı çıxacaqdı).

## 4. Əlavə Alətlərdən Öyrəndiklərim

- **`ParquetFile(...).metadata`:** `sales_2026201122_zstd.parquet` faylının 2 row group-a bölündüyünü (`id`: `1..1,048,576`) və hər sütun üçün `min/max` statistikalarının (`amount`: `0.15`–`2792.2`) saxlandığını, bunun da filtrasiya zamanı blok atlamağa imkan verdiyini gördüm.
- **`duckdb.sql("DESCRIBE ...")` vs `pandas.dtypes`:** Vergüllü sətirlərə görə hər iki alət `amount` sütununu mətn (`VARCHAR`/`str`) kimi tanıdı, lakin DuckDB `sold_at` sütununu avtomatik `DATE` kimi aşkarladı, Pandas isə `str` saxladı.