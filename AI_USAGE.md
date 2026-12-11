# AI Alətlərindən İstifadə Qeydi

Bu tapşırıqda AI köməkçisindən aşağıdakı məqsədlərlə istifadə olunub:
- **Mühit və PowerShell əmrləri:** Windows PowerShell-də `head`, `wc -l` və `du -h` əmrlərinin ekvivalentlərini (`Select-Object`, `Get-Content`, `Get-Item`) müəyyənləşdirmək.
- **Kod strukturu:** `src/stream_processor.py`, `src/format_benchmark.py` və `src/engine_comparison.py` fayllarında `dataclass` əsaslı təmiz modul strukturu qurmaq və `tracemalloc` ölçmə şablonunu yazmaq.
- **Hesabat strukturu:** Öz kompüterimdə (`M2026201122` dataseti ilə) aldığım real ölçmə nəticələrini `REPORT.md` və `DECISIONS.md` fayllarında cədvəl və struktur halına salmaq.

Bütün skriptlər öz kompüterimdə öz tələbə ID-m ilə icra olunub, nəticələr şəxsən yoxlanılıb və kodun hər hissəsini müdafiədə izah edib dəyişdirə bilirəm.