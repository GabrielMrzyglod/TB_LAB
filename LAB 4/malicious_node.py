from argparse import ArgumentParser
from flask import Flask, jsonify
from blockchain import Blockchain

app = Flask(__name__)
fake = Blockchain()

parser = ArgumentParser()
parser.add_argument("-v", "--variant", default="A", choices=["A", "B", "C"], help="Wariant ataku: A, B lub C")
parser.add_argument("-p", "--port", default=5003, type=int)
args, _ = parser.parse_known_args()


def prepare_chain(variant):
    global fake
    if variant == "A":
        # Wariant A: wydobycie 5 bloków (długość 6) z trudnością 4, zmiana kwoty w bloku 2 BEZ ponownego wydobycia
        fake = Blockchain(difficulty=4)
        for _ in range(5):
            fake.mine("attacker")
        fake.chain[1]["transactions"][0]["amount"] = 1000

    elif variant == "B":
        # Wariant B: wydobycie łańcucha (np. 6 bloków -> długość 7) z mniejszą trudnością = 2
        fake = Blockchain(difficulty=2)
        for _ in range(6):
            fake.mine("attacker")

    elif variant == "C":
        # Wariant C: wydobycie dłuższego łańcucha (np. 6 bloków -> długość 7), zmiana transakcji
        # i PONOWNE wydobycie wszystkich zmodyfikowanych bloków z właściwą trudnością (4)
        fake = Blockchain(difficulty=4)
        for _ in range(6):
            fake.mine("attacker")

        # Manipulacja kwotą w bloku nr 2
        fake.chain[1]["transactions"][0]["amount"] = 1000

        # Ponowne przeliczenie Proof of Work (re-mining) od bloku 2 do końca łańcucha
        for i in range(1, len(fake.chain)):
            fake.chain[i]["previous_hash"] = fake.hash(fake.chain[i - 1])
            fake.proof_of_work(fake.chain[i])


@app.get("/chain")
def chain():
    if args.variant == "A":
        # Węzeł dodatkowo "kłamie" na temat długości łańcucha
        return jsonify({"chain": fake.chain, "length": 999}), 200
    return jsonify({"chain": fake.chain, "length": len(fake.chain)}), 200


if __name__ == "__main__":
    prepare_chain(args.variant)
    app.run(host="127.0.0.1", port=args.port)
