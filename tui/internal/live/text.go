package live

import (
	"encoding/json"
	"strconv"
	"strings"
	"unicode"

	"github.com/charmbracelet/x/ansi"
)

// Clean makes model output safe to print: escape sequences and control
// characters would otherwise reach the terminal, and tabs have no fixed width.
func Clean(s string) string {
	s = ansi.Strip(s)
	return strings.TrimSpace(strings.Map(func(r rune) rune {
		switch {
		case r == '\n':
			return r
		case r == '\t':
			return ' '
		case unicode.IsControl(r):
			return -1
		}
		return r
	}, s))
}

// Words turns an engine identifier such as "medical_station" into words.
func Words(s string) string { return strings.ReplaceAll(s, "_", " ") }

// Num prints a number without a pointless ".0".
func Num(v float64) string { return strconv.FormatFloat(v, 'f', -1, 64) }

var titles = map[string]bool{
	"dr": true, "mr": true, "mrs": true, "ms": true, "prof": true, "professor": true,
	"officer": true, "captain": true, "chief": true, "sergeant": true, "father": true, "sister": true, "the": true,
}

// nameEveryone derives the names shown on screen and the words that count as
// calling somebody by name. The engine numbers everybody ("Mei-Lin Wu #7"); the
// number is only kept when two people would otherwise look the same.
func (s *State) nameEveryone() {
	base := func(name string) string {
		if i := strings.LastIndex(name, " #"); i > 0 {
			if _, err := strconv.Atoi(name[i+2:]); err == nil {
				return name[:i]
			}
		}
		return name
	}
	count := map[string]int{}
	for _, p := range s.People {
		count[base(p.Name)]++
	}
	for _, p := range s.People {
		b := base(p.Name)
		p.Display = b
		if count[b] > 1 {
			p.Display = p.Name
		}
		p.Short = shortName(b) + strings.TrimPrefix(p.Display, b)
		p.tokens = p.tokens[:0]
		for _, w := range nameWords(b) {
			if len(w) >= 3 && !titles[strings.ToLower(w)] {
				p.tokens = append(p.tokens, w)
			}
		}
	}
}

// shortName drops a leading title and a quoted nickname.
func shortName(name string) string {
	var keep []string
	for i, w := range strings.Fields(name) {
		if strings.HasPrefix(w, `"`) || (i == 0 && titles[strings.ToLower(strings.TrimSuffix(w, "."))]) {
			continue
		}
		keep = append(keep, w)
	}
	if len(keep) == 0 {
		return name
	}
	return strings.Join(keep, " ")
}

// nameWords splits text into capitalisation-preserving words. Hyphens stay
// inside a word so "Mei-Lin" is one name.
func nameWords(s string) []string {
	return strings.FieldsFunc(strings.NewReplacer("'s", " ", "\u2019s", " ").Replace(s), func(r rune) bool {
		return !unicode.IsLetter(r) && r != '-'
	})
}

func wordSet(s string) map[string]bool {
	set := map[string]bool{}
	for _, w := range nameWords(s) {
		set[w] = true
	}
	return set
}

// namedIn matches case-sensitively, so a person called Hope is not addressed by
// every sentence with the word "hope" in it.
func (p *Person) namedIn(words map[string]bool) bool {
	for _, t := range p.tokens {
		if words[t] {
			return true
		}
	}
	return false
}

// sharesName reports whether the words that name p also name q, and no other
// word singles p out.
func (p *Person) sharesName(q *Person, words map[string]bool) bool {
	shared := false
	for _, t := range p.tokens {
		if !words[t] {
			continue
		}
		both := false
		for _, o := range q.tokens {
			if o == t {
				both = true
				break
			}
		}
		if !both {
			return false
		}
		shared = true
	}
	return shared
}

// Readable renders a partly generated reply for people. Agents answer in JSON;
// while it streams in, this shows the text of the fields received so far rather
// than braces and quotes. Text that is not JSON is returned as it is.
func Readable(raw string) string {
	raw = strings.TrimSpace(raw)
	raw = strings.TrimSpace(strings.TrimPrefix(strings.TrimPrefix(raw, "```json"), "```"))
	if !strings.HasPrefix(raw, "{") {
		return Clean(raw)
	}
	var out []string
	key, expectValue := "", false
	for i := 1; i < len(raw); {
		switch c := raw[i]; {
		case c == '"':
			end, closed := i+1, false
			for end < len(raw) {
				if raw[end] == '\\' {
					end += 2
					continue
				}
				if raw[end] == '"' {
					closed = true
					break
				}
				end++
			}
			if end > len(raw) {
				end = len(raw)
			}
			text := unquote(raw[i+1 : end])
			if expectValue {
				if text != "" {
					out = append(out, Words(key)+": "+text)
				}
				expectValue = false
			} else if closed {
				key = text
			}
			i = end + 1
		case c == ':':
			expectValue = true
			i++
		case c == ',' || c == '{' || c == '}' || c == '[' || c == ']':
			expectValue = c == '[' && expectValue
			i++
		default:
			i++
		}
	}
	return Clean(strings.Join(out, "\n"))
}

func unquote(s string) string {
	// An escape cut off mid-stream would make the literal invalid.
	for strings.HasSuffix(s, `\`) {
		s = s[:len(s)-1]
	}
	var v string
	if json.Unmarshal([]byte(`"`+s+`"`), &v) == nil {
		return v
	}
	return s
}
