"""Read one synthetic, three-column Textract table. No image or API call."""
import argparse
import re


def example(total):
    cells = []
    words = []
    # Deliberately shuffled. A child's ID, not its position in Blocks, joins the data.
    for column, text in [(3, total), (1, "12,000"), (2, "2")]:
        word = f"w{column}"
        words.append({"Id": word, "BlockType": "WORD", "Text": text})
        cells.append({"Id": f"c{column}", "BlockType": "CELL", "RowIndex": 1,
                      "ColumnIndex": column, "Relationships": [{"Type": "CHILD", "Ids": [word]}]})
    table = {"Id": "t", "BlockType": "TABLE",
             "Relationships": [{"Type": "CHILD", "Ids": ["c2", "c3", "c1"]}]}
    return {"Blocks": words + [table] + cells}


def extract(response):
    blocks = response["Blocks"]
    index = {block["Id"]: block for block in blocks}
    if len(blocks) != len(index):
        raise ValueError("duplicate block ID")

    def children(block):
        return [index[key] for edge in block.get("Relationships", [])
                if edge["Type"] == "CHILD" for key in edge["Ids"]]

    table, = (block for block in blocks if block["BlockType"] == "TABLE")
    values = {}
    for cell in children(table):
        col = cell["ColumnIndex"]
        if cell["BlockType"] != "CELL" or cell["RowIndex"] != 1 or col in values:
            raise ValueError("unexpected cell")
        word, = children(cell)
        text = word["Text"]
        if word["BlockType"] != "WORD" or not re.fullmatch(r"[0-9]+|[0-9]{1,3}(,[0-9]{3})+", text):
            raise ValueError("invalid integer")
        values[col] = int(text.replace(",", ""))
    if set(values) != {1, 2, 3}:
        raise ValueError("missing or extra column")
    return values[1], values[2], values[3]


def audit(response):
    try:
        unit, qty, seen = extract(response)
    except (KeyError, ValueError, TypeError, AttributeError):
        return "review=structure"
    expected = unit * qty
    result = "match" if expected == seen else "review"
    return f"expected={expected} seen={seen} result={result}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("total")
    print(audit(example(parser.parse_args().total)))
