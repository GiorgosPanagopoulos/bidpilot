from app.ingestion.ted import clean_title
from app.matching.text import phrase_in, words


def test_greek_inflection_and_accents_match():
    text = words("Υπηρεσίες ανάπτυξης λογισμικού και συντήρησης ΠΛΗΡΟΦΟΡΙΑΚΩΝ ΣΥΣΤΗΜΑΤΩΝ")
    assert phrase_in("ανάπτυξη λογισμικού", text)
    assert phrase_in("πληροφοριακά συστήματα", text)
    assert phrase_in("συντήρηση λογισμικού", text)


def test_all_words_of_the_phrase_are_needed():
    text = words("Προμήθεια λογισμικού γραφείου")
    assert not phrase_in("ανάπτυξη λογισμικού", text)


def test_empty_phrase_never_matches():
    assert not phrase_in("", words("οτιδήποτε"))


def test_clean_title_strips_country_prefix():
    assert clean_title("Ελλάδα – Υπηρεσίες προγραμματισμού") == "Υπηρεσίες προγραμματισμού"
    assert clean_title("Greece - Software services") == "Software services"
    assert clean_title("Ελλάδα") == "Ελλάδα"
    assert clean_title("Ανάπτυξη συστήματος στην Ελλάδα") == "Ανάπτυξη συστήματος στην Ελλάδα"
