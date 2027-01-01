# استيراد قواميس GoldenDict إلى glossary-api

**التاريخ:** 2027-01-02 · **النطاق:** سلسلة أدوات مصادر القواميس (ADR: وثيقة مرافقة لمستودعات المنظومة)

## الفكرة

أي قاموس يعمل في GoldenDict (StarDict / MDX / DSL / BGL) يمكن تحويله إلى CSV
متوافق تماماً مع نقطة `/api/merge` الموجودة أصلاً هنا — فيتحول القاموس إلى
مصطلحات قابلة للبحث عبر FTS5 بواجهة RTL.

## الاستخدام

```bash
# 1) مثبّت المحول مرة واحدة (أداة خارجية GPL — لا تدخل في تبعيات هذا المستودع):
pip install pyglossary

# 2) حوّل أي قاموس:
python3 tools/import_glossary_dict.py AlMawrid.mdx --direction en2ar -o almawrid.csv

# 3) ارفع الناتج:
#    - من الواجهة: منطقة الرفع (upload zone) تقبل CSV مباشرة، أو:
curl -F "file=@almawrid.csv" http://localhost:7860/api/merge
```

## الأعمدة الناتجة (تطابق `BulkImport`/`merge` في app.py)

| العمود | القيمة |
|---|---|
| english / arabic | حسب `--direction` (الكلمة والترجمة الأولى) |
| definition_en / definition_ar | باقي البدائل مفصولة بـ `\|` |
| category | `Dictionary` افتراضياً (`--category`) |
| source | اسم ملف القاموس الأصلي (provenance) |
| term_type / confidence / notes | general / 0.7 / سطر إسناد الاستيراد |

## ملاحظات الترخيص

- **pyglossary (GPL-3.0)** تُشغَّل كأداة CLI خارجية عبر subprocess — لا تُستورد
  ولا تُوزع مع هذا المستودع، فيبقى ترخيص glossary-api بلا تغيير.
- القواميس التجارية (المورد، Stedman's…) محتواها محفوظ الحقوق: الاستيراد
  **للاستخدام المحلي الشخصي**؛ لا ترفع ملفاتها أو نواتجها الكاملة إلى أي مستودع عام.
- سجل الإسناد الكامل في مستودع `omni-medical-dictionaries` →
  `docs/DICTIONARY_SOURCES.md` (single source of truth للمصادر).
