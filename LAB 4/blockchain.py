import hashlib
import json
import copy
from time import time
from urllib.parse import urlparse
import requests


class Blockchain:
    def __init__(self, difficulty=4):
        self.chain = []
        self.current_transactions = []
        self.nodes = set()
        self.difficulty = difficulty
        self.create_genesis_block()

    def create_genesis_block(self):
        genesis = {
            "index": 1,
            "timestamp": 0,
            "transactions": [],
            "nonce": 0,
            "previous_hash": "0" * 64,
        }
        self.chain.append(genesis)

    def register_node(self, address):
        parsed = urlparse(address)
        if parsed.netloc:
            self.nodes.add(parsed.netloc)
        elif parsed.path:
            self.nodes.add(parsed.path)
        else:
            raise ValueError("Niepoprawny adres węzła")

    @staticmethod
    def hash(block):
        block_string = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    @property
    def last_block(self):
        return self.chain[-1]

    def get_balance(self, address):
        balance = 0

        # 1. Sumowanie z zatwierdzonych bloków w łańcuchu
        for block in self.chain:
            for tx in block.get("transactions", []):
                if tx["sender"] == address:
                    balance -= tx["amount"]
                if tx["recipient"] == address:
                    balance += tx["amount"]

        # 2. Sumowanie z puli oczekujących transakcji (mempool)
        for tx in self.current_transactions:
            if tx["sender"] == address:
                balance -= tx["amount"]
            if tx["recipient"] == address:
                balance += tx["amount"]

        return balance

    def new_transaction(self, sender, recipient, amount):
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("Kwota musi być liczbą dodatnią.")
        if not isinstance(sender, str) or not sender.strip():
            raise ValueError("Nadawca musi być niepustym ciągiem znaków.")
        if not isinstance(recipient, str) or not recipient.strip():
            raise ValueError("Odbiorca musi być niepustym ciągiem znaków.")
        if sender == recipient:
            raise ValueError("Nadawca i odbiorca nie mogą być sobie równi.")

        if sender != "0":
            current_balance = self.get_balance(sender)
            if current_balance < amount:
                raise ValueError(
                    f"Odrzucono: {sender} próbuje wysłać {amount}, ale ma tylko {current_balance} na koncie."
                )

        self.current_transactions.append({
            "sender": sender,
            "recipient": recipient,
            "amount": amount,
        })

        return self.last_block["index"] + 1

    def proof_of_work(self, block):
        block["nonce"] = 0
        computed_hash = self.hash(block)
        while not computed_hash.startswith("0" * self.difficulty):
            block["nonce"] += 1
            computed_hash = self.hash(block)
        return computed_hash

    def mine(self, miner_address):
        reward = {"sender": "0", "recipient": miner_address, "amount": 1}

        block = {
            "index": len(self.chain) + 1,
            "timestamp": time(),
            "transactions": [reward] + self.current_transactions,
            "nonce": 0,
            "previous_hash": self.hash(self.last_block),
        }

        self.proof_of_work(block)
        self.current_transactions = []
        self.chain.append(block)

        return block

    def valid_chain(self, chain):
        if not isinstance(chain, list) or len(chain) == 0:
            return False

        if chain[0] != self.chain[0]:
            return False

        for i in range(1, len(chain)):
            previous_block = chain[i - 1]
            current_block = chain[i]

            if current_block["previous_hash"] != self.hash(previous_block):
                return False

            if not self.hash(current_block).startswith("0" * self.difficulty):
                return False

        return True

    def resolve_conflicts(self):
        new_chain = None
        max_length = len(self.chain)

        for node in self.nodes:
            try:
                response = requests.get(f"http://{node}/chain", timeout=5)
            except requests.RequestException:
                continue  # węzeł niedostępny

            if response.status_code != 200:
                continue

            try:
                chain = response.json()["chain"]
                # Nie ufamy polu "length" – liczymy długość samodzielnie
                valid = len(chain) > max_length and self.valid_chain(chain)
            except (ValueError, KeyError, TypeError):
                continue  # odpowiedź w niepoprawnym formacie

            if valid:
                max_length, new_chain = len(chain), chain

        if new_chain:
            old_chain = self.chain
            old_pending = list(self.current_transactions)

            # Zbiór transakcji (nie-coinbase) zatwierdzonych już w nowym łańcuchu
            new_chain_txs = []
            for block in new_chain:
                for tx in block.get("transactions", []):
                    if tx.get("sender") != "0":
                        new_chain_txs.append(tx)

            # Transakcje z odrzuconych bloków starego łańcucha + dotychczasowe oczekujące
            candidate_txs = []
            for block in old_chain:
                for tx in block.get("transactions", []):
                    if tx.get("sender") != "0":
                        candidate_txs.append(tx)
            for tx in old_pending:
                if tx.get("sender") != "0":
                    candidate_txs.append(tx)

            # Usuwamy te transakcje, które są już obecne w nowym łańcuchu
            remaining_new_txs = list(new_chain_txs)
            orphaned_txs = []
            for tx in candidate_txs:
                if tx in remaining_new_txs:
                    remaining_new_txs.remove(tx)
                else:
                    orphaned_txs.append(tx)

            # Podmieniamy łańcuch i czyścimy pulę oczekujących przed ponowną weryfikacją sald
            self.chain = new_chain
            self.current_transactions = []

            # Przywracamy transakcje z odrzuconych bloków po sprawdzeniu salda nadawcy
            for tx in orphaned_txs:
                sender = tx["sender"]
                amount = tx["amount"]
                if self.get_balance(sender) >= amount:
                    self.current_transactions.append(tx)

            return True

        return False
