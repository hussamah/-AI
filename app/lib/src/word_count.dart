/// Word counter matching the server's definition (Arabic and Latin words).
final _word = RegExp(r"[\p{L}\p{N}_]+(?:['’][\p{L}]+)?", unicode: true);

int countWords(String text) => _word.allMatches(text).length;
