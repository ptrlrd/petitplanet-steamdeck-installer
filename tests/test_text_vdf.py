import pytest

from petit_planet_deck import text_vdf
from petit_planet_deck.text_vdf import TextVdfError

STEAM_CONFIG = r'''"InstallConfigStore"
{
	// written by Steam
	"Software"
	{
		"valve"
		{
			"Steam"
			{
				"BaseInstallFolder_1"		"C:\\Games"
				"Quote"		"say \"hi\""
			}
		}
	}
}
'''


def test_reads_nested_sections_and_escapes():
    tree = text_vdf.loads(STEAM_CONFIG)

    steam = tree["InstallConfigStore"]["Software"]["valve"]["Steam"]
    assert steam["BaseInstallFolder_1"] == "C:\\Games"
    assert steam["Quote"] == 'say "hi"'


def test_round_trips_without_losing_values():
    tree = text_vdf.loads(STEAM_CONFIG)

    assert text_vdf.loads(text_vdf.dumps(tree)) == tree


def test_reads_unquoted_tokens():
    assert text_vdf.loads("key value") == {"key": "value"}


def test_rejects_unbalanced_braces():
    with pytest.raises(TextVdfError):
        text_vdf.loads('"key" { "nested" "value"')
