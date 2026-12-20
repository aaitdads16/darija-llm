# Rater guide — "Would a Moroccan write this?" / Guide des évaluateurs

You received this guide and ONE file, `reviewer_X.csv`, with about 280
short sentences written in Latin letters (Arabizi). Please read your
language below. Vous avez reçu ce guide et UN fichier `reviewer_X.csv`
d'environ 280 phrases courtes en lettres latines (arabizi).

---

## English

### What we ask

For each row, read the sentence in `text` and answer one question:

> **Would a real Moroccan actually write this, in a message or a post?**

Judge how it is *written*: spelling, choice of letters and digits
(3, 7, 9, 2, 5…), words, word order. The topic does not matter, and
the sentence may come from the middle of a longer text, so a missing
start or end is fine. Do not look anything up and do not ask other
raters; your own first judgement is what we need.

Fill in:

- `rating`: exactly one of `yes`, `borderline`, `no` (these English
  words, lower case).
  - `yes` = a Moroccan could have typed exactly this. Small typos that
    real people make are fine. Spelling varies between people (`dyal` /
    `dial`, `wach` / `wech`); any spelling a real Moroccan would use is `yes`.
  - `borderline` = understandable, but something is a bit off; you would
    not be sure a Moroccan wrote it.
  - `no` = a Moroccan would not write it like this.
- `error_tags`: only if you chose `borderline` or `no`. One or more of
  these words, separated by `;`:
  - `spelling` — letters or digits used in a way Moroccans don't
    (too many digits, wrong digit, strange vowels, Arabic marks left in);
  - `msa` — it sounds like Fusha / Modern Standard Arabic, not Darija;
  - `other_dialect` — Egyptian, Levantine, Algerian, Gulf…;
  - `word_choice` — a word Moroccans would not use here;
  - `grammar_order` — word order or grammar is wrong;
  - `meaning_unclear` — you cannot understand it;
  - `other` — explain in `notes`.
- `how_would_you_write_it` (optional, very useful): if the sentence is
  `borderline` or `no` but you understand it, type how *you* would
  write the same sentence in Arabizi.
- `notes` (optional): anything else.

Do not change the `row`, `key` or `text` columns, and do not add or
delete rows. Some rows are deliberately broken to check the file works
— just rate them honestly like the rest.

### Time and practicalities

- At an assumed 60–100 ratings an hour (an assumption from our cost
  model, not a measurement; please tell Aymane how long it really took),
  your file is about 3–5 hours. You can stop and continue later.
- Open the file in Excel, LibreOffice or Google Sheets. Save it as CSV
  (UTF-8) with the same name and send it back to Aymane.
- Your file is anonymous (a letter, not your name). Pay and deadline are
  as agreed with Aymane.

---

## Français

### Ce que nous demandons

Pour chaque ligne, lisez la phrase dans `text` et répondez à une seule
question :

> **Est-ce qu'un vrai Marocain écrirait vraiment ça, dans un message ou un post ?**

Jugez la *façon d'écrire* : orthographe, choix des lettres et des
chiffres (3, 7, 9, 2, 5…), mots, ordre des mots. Le sujet n'a pas
d'importance, et la phrase peut venir du milieu d'un texte plus long :
un début ou une fin qui manque, ce n'est pas grave. Ne cherchez rien et
ne demandez pas aux autres évaluateurs ; c'est votre propre jugement qui
compte.

Remplissez :

- `rating` : exactement un de `yes`, `borderline`, `no` (ces mots
  anglais, en minuscules).
  - `yes` = un Marocain aurait pu taper exactement ça. Les petites fautes
    que font les vrais gens sont acceptées. L'orthographe varie selon
    les personnes (`dyal` / `dial`, `wach` / `wech`) ; toute orthographe
    qu'un vrai Marocain utiliserait, c'est `yes`.
  - `borderline` = compréhensible, mais quelque chose cloche un peu ; vous
    n'êtes pas sûr qu'un Marocain l'ait écrit.
  - `no` = un Marocain n'écrirait pas comme ça.
- `error_tags` : seulement si vous avez choisi `borderline` ou `no`. Un ou
  plusieurs de ces mots, séparés par `;` :
  - `spelling` — lettres ou chiffres utilisés comme les Marocains ne le
    font pas (trop de chiffres, mauvais chiffre, voyelles bizarres, signes
    arabes restés dans le texte) ;
  - `msa` — ça sonne comme de la fusha / l'arabe standard, pas de la darija ;
  - `other_dialect` — égyptien, levantin, algérien, golfe… ;
  - `word_choice` — un mot qu'un Marocain n'utiliserait pas ici ;
  - `grammar_order` — ordre des mots ou grammaire incorrects ;
  - `meaning_unclear` — vous ne comprenez pas ;
  - `other` — expliquez dans `notes`.
- `how_would_you_write_it` (facultatif, très utile) : si la phrase est
  `borderline` ou `no` mais que vous la comprenez, tapez comment *vous*
  écririez la même phrase en arabizi.
- `notes` (facultatif) : toute autre remarque.

Ne modifiez pas les colonnes `row`, `key` et `text`, et n'ajoutez ni ne
supprimez de lignes. Certaines lignes sont volontairement cassées pour
vérifier que le fichier fonctionne : notez-les honnêtement comme les autres.

### Durée et pratique

- À 60–100 évaluations par heure (une hypothèse de notre modèle de coût,
  pas une mesure ; dites à Aymane combien de temps cela vous a vraiment
  pris), votre fichier représente environ 3 à 5 heures. Vous pouvez vous
  arrêter et reprendre plus tard.
- Ouvrez le fichier dans Excel, LibreOffice ou Google Sheets.
  Enregistrez-le en CSV (UTF-8) sous le même nom et renvoyez-le à Aymane.
- Votre fichier est anonyme (une lettre, pas votre nom). Rémunération et
  délai : selon votre accord avec Aymane.
