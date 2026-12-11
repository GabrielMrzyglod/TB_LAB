import requests

API = "https://mempool.space/api"
GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def main():
    block = requests.get(f"{API}/block/{GENESIS_HASH}", timeout=10).json()
    txids = requests.get(f"{API}/block/{GENESIS_HASH}/txids", timeout=10).json()
    coinbase_tx = requests.get(f"{API}/tx/{txids[0]}", timeout=10).json()

    scriptsig_hex = coinbase_tx["vin"][0]["scriptsig"]
    decoded = bytes.fromhex(scriptsig_hex).decode("ascii", errors="replace")

    print(f"Skrót bloku:      {block['id']}")
    print(f"Znacznik czasu:   {block['timestamp']}")
    print(f"Nonce:            {block['nonce']}")
    print(f"Trudność:         {block['difficulty']}")
    print(f"Liczba transakcji:{block['tx_count']}")
    print(f"Nagroda:          {coinbase_tx['vout'][0]['value'] / 1e8:.8f} BTC")
    print(f"scriptsig (hex):  {scriptsig_hex}")
    print(f"Zdekodowany tekst:{decoded}")


if __name__ == "__main__":
    main()
