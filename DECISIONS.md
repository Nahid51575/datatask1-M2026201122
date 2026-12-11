# Qərar Jurnalı (DECISIONS)

## Qərar 1: Vergüllü `amount` sətirlərini silmək əvəzinə normallaşdırmaq
- **Seçilən:** `ValueError` verən sətirlərdə vergülü nöqtə ilə əvəzləyib (`replace(",", ".")`) `float`-a çevirmək.
- **Rədd edilən:** Xətalı sətirləri `try/except` ilə atmaq (`continue`).
- **Səbəb:** `sales_2026201122.csv` faylında bu hal **3,248 sətirdə** baş verir və onların cəmi **109,138.95** (ümumi satışın **0.3044%**-i) təşkil edir. Dəyərlər etibarlı rəqəmlər olduğu üçün onları silmək maliyyə hesabatında süni itki yaradardı.

## Qərar 2: Analitik saxlama formatı kimi Parquet (zstd) seçmək
- **Seçilən:** `Parquet (zstd)` (`5.19 MB`, tam oxuma `0.0689 s`, yalnız `amount` `0.0177 s`).
- **Rədd edilən:** `JSON Lines` (`95.49 MB`, tam oxuma `4.3780 s`), `CSV` (`44.27 MB`) və `Parquet (snappy)` (`8.39 MB`, tam oxuma `0.1768 s`).
- **Səbəb:** `zstd` fayl ölçüsünü CSV-yə nəzərən 8.5 dəfə, `snappy`-yə nəzərən isə 38% daha çox kiçildir. Yazma müddəti `snappy`-dən cəmi `0.13 s` çox (`0.4791 s` vs `0.3501 s`) olsa da, tam oxumada daha sürətlidir və sütunlu oxumada (`0.0177 s`) praktik olaraq eyni sürəti verir.

## Qərar 3: Böyük fayl aqreqasiyası üçün əsas mühərrik kimi DuckDB seçmək
- **Seçilən:** DuckDB SQL (`0.3861 s`).
- **Rədd edilən:** Saf Python generator (`10.4639 s`) və Pandas `chunksize=100,000` (`3.1295 s`).
- **Səbəb:** `1,085,118` sətir üzərində DuckDB Python generatorundan **27.1 dəfə**, Pandas chunk-lardan isə **8.1 dəfə** sürətli işlədi və 2 onluq dəqiqliklə eyni nəticəni (`35,859,327.51`) verdi. Python generator yalnız yaddaşı ciddi məhdud olan və əlavə kitabxana quraşdırıla bilməyən mühitlər üçün uyğundur.