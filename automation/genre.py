# -*- coding: utf-8 -*-
"""
Aaj ka genre aur cast.

Channel horror hi nahi rahega — teen tarah ki video chalti rahengi:
  horror   : bhoot, sach mein
  mystery  : bhoot jaisa lagta hai, par aakhir mein pata chalta hai insaan tha
  suspense : pata hi nahi chalta — sirf sawaal reh jaata hai

Har din apne aap badalta hai (date se), isliye hafte mein teeno aate hain.
Clips aur build, dono isi file se genre lete hain — isliye dono ek jaisa sochte hain.
"""
import datetime

GENRES = ["horror", "mystery", "suspense"]

# genre ke hisaab se jagah — mystery karagar, suspense raasta
PLACES = {
    "horror": None,   # content_bank ki apni list
    "mystery": ["बंद कोठी", "पुराना रेलवे स्टेशन", "खंडहर स्कूल", "सूनी हवेली",
                "बंद कारखाना", "पुरानी चक्की", "बंद गोदाम"],
    "suspense": ["जंगल का रास्ता", "पहाड़ी का मोड़", "बांध का पुल", "सुनसान बस स्टैंड",
                 "नहर का किनारा", "पुरानी सुरंग", "सूखा तालाब"],
}

# genre ke hisaab se khatam hone wali line
REVEAL = {
    "mystery": (
        "उस रात के बाद गाँव में एक बात फैल गई — कि {gplace} में भूत नहीं, एक आदमी था। "
        "एक आदमी, जो {number} साल से वहीं छिपा बैठा था, और जिसे सबने साया समझा। "
        "जो लोग उस जगह से गुज़रे, उन्होंने डर देखा — और उस डर का फ़ायदा उस आदमी ने उठाया।"
    ),
    "suspense": (
        "सच आज तक नहीं खुला। न वो आवाज़ मिली, न वो साया। बस इतना पता है कि {gplace} में "
        "आज भी एक कमरा है जिसका दरवाज़ा बंद है — और उस दरवाज़े के पीछे से आज भी आवाज़ आती है।"
    ),
}

TITLES = {
    "mystery": ["{gplace} का राज़", "{village} में वो रात", "{gplace} में कौन था?"],
    "suspense": ["{gplace} से कोई नहीं लौटा", "{village} का आख़िरी रास्ता", "{gplace} की आवाज़"],
}


def _day(d=None):
    return d or datetime.date.today()


def today_genre(d=None):
    """Aaj ka genre. Teen din mein teeno genre ek-ek baar."""
    return GENRES[_day(d).toordinal() % len(GENRES)]


def cast_seed(d=None):
    """Aaj ke logon ka seed — kapde, rang, shakal isse badalte hain."""
    return _day(d).toordinal() * 37 + 11


def ghost_kind(d=None):
    """Aaj ka bhoot: 0 aurat, 1 ladki, 2 budha, 3 kaala saaya."""
    return _day(d).toordinal() % 4


def ghost_mode(genre):
    """mystery mein bhoot nahi — ek aadmi. Baaki mein bhoot."""
    return "0" if genre == "mystery" else "1"


def places(genre):
    return PLACES.get(genre)
