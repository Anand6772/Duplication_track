"""Training-data labels (NOT part of the app). core phrase -> (language, label)
label: 1 = Delete, 0 = Do Not Delete.  A "- not usable" reason never changes it."""
import re

D, K = 1, 0
CORE = {}


def add(lang, label, *phrases):
    for p in phrases:
        CORE[p] = (lang, label)


# --- Delete ---------------------------------------------------------------
add("en", D, "delete")
add("de", D, "löschen", "bitte löschen", "entfernen", "löschen nicht verwertbar")
add("nl", D, "wissen", "schrappen", "verwijderen")
add("fr", D, "effacer", "supprimer")
add("es", D, "borrar", "eliminar", "suprimir", "para eliminar")
add("pt", D, "apagar", "excluir")
add("it", D, "cancellare", "eliminare", "rimuovere", "elimina")
add("ro", D, "a elimina", "șterge", "ștergere")
add("dn", D, "slet", "slett", "slette", "slettes", "fjerne")      # Danish / Norwegian
add("sv", D, "radera", "raderas", "ta bort")
add("fi", D, "poistaa", "poistetaan", "pyyhkiä")
add("cs", D, "mazat", "smazat", "odstranit")
add("pl", D, "usunąć", "skasować", "kasować")
add("hu", D, "törölni", "törlés", "eltávolítani")
add("tr", D, "sil", "silmek", "kaldırmak")
add("id", D, "hapus", "menghapus", "menghilangkan")
add("vi", D, "xóa", "xóa bỏ", "loại bỏ")
add("el", D, "διαγράφω", "διαγράψτε", "διαγραφή")
add("ru", D, "удалить", "удалять", "стереть")
add("uk", D, "видалити", "видаляти", "стерти")
add("ar", D, "حذف", "احذف", "إزالة")
add("hi", D, "डिलीट करना", "मिटाना", "हटाना", "हटाएं")
add("zh", D, "删除", "删掉", "移除")
add("ja", D, "削除", "削除する", "消去する")
add("ko", D, "삭제", "삭제하다", "제거하다")
add("te", D, "తొలగించు")
add("ml", D, "ഇല്ലാതാക്കുക")

# --- Do Not Delete -----------------------------------------------------------
add("en", K, "do not delete")
add("de", K, "nicht löschen", "bitte nicht löschen", "nicht entfernen")
add("nl", K, "niet wissen", "niet schrappen", "niet verwijderen")
add("fr", K, "ne pas effacer", "ne pas supprimer", "à ne pas supprimer")
add("es", K, "no borrar", "no eliminar", "no suprimir", "no para eliminar")
add("pt", K, "não apagar", "não eliminar", "não excluir")
add("it", K, "non cancellare", "non eliminare", "non rimuovere")
add("ro", K, "nu elimina", "nu șterge", "să nu se șteargă")
add("dn", K, "ikke slett", "ikke slette", "ikke slettes", "slet ikke", "må ikke slettes")
add("sv", K, "radera inte", "inte radera", "får inte raderas", "ta inte bort")
add("fi", K, "ei poisteta", "ei saa poistaa", "älä poista")
add("cs", K, "nesmazat", "nemazat", "neodstraňovat")
add("pl", K, "nie usuwać", "nie skasować", "nie kasować")
add("hu", K, "ne töröld", "ne törölje", "nem szabad törölni")
add("tr", K, "silme", "silmeyin", "silinmemeli")
add("id", K, "jangan hapus", "jangan menghapus")
add("vi", K, "không xóa", "không được xóa", "đừng xóa")
add("el", K, "μη διαγράψετε", "μην διαγράφετε", "να μη διαγραφεί")
add("ru", K, "не удалять", "не стирать")
add("uk", K, "не видалити", "не видаляти", "не стирати")
add("ar", K, "لا تحذف", "عدم الحذف", "لا تقم بالحذف")
add("hi", K, "न हटाएं", "मत हटाना", "हटाना नहीं", "हटाएं नहीं")
add("zh", K, "不删除", "不要删除", "请勿删除")
add("ja", K, "削除しない", "削除しないで", "削除禁止")
add("ko", K, "삭제 금지", "삭제하지 마세요", "삭제하지 않다")
add("ml", K, "നീക്കം ചെയ്യരുത്")

# Ambiguous in the data (no delete word, or a typo): left out of training and tests.
SKIP = {"borrador", "eliminae", "ne pas utiliser", "nicht verwenden", "não usar",
        "granite valley capital", "sterling island ventures"}


def lookup(phrase):
    """phrase text (company already removed) -> (language, label) | None | 'skip'"""
    p = re.sub(r"[()\[\]]", "", phrase.lower()).strip(" -")
    if p == "":
        return ("none", K)                       # plain company name
    if p in SKIP:
        return "skip"
    if p in CORE:
        return CORE[p]
    first = re.split(r"\s+-\s+", p)[0].strip()
    if first in SKIP:
        return "skip"
    return CORE.get(first)
