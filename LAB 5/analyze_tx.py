import argparse
import math
import requests

NETWORKS = {
    "mainnet": "https://mempool.space/api",
    "signet": "https://mempool.space/signet/api",
    "testnet4": "https://mempool.space/testnet4/api",
}

DEFAULT_TXID = "ec3de8a4a62a735b104b726e36616a755e3d6df46eebf4bec7f7301e9d12a8db"


def analyze_transaction(txid: str, network: str = "mainnet"):
    api = NETWORKS[network]
    tx = requests.get(f"{api}/tx/{txid}", timeout=10).json()
    tip_height = int(requests.get(f"{api}/blocks/tip/height", timeout=10).text.strip())

    is_coinbase = any(vin.get("is_coinbase") or vin.get("prevout") is None for vin in tx["vin"])
    total_out = sum(vout["value"] for vout in tx["vout"])
    vsize = math.ceil(tx["weight"] / 4)

    status = tx.get("status", {})
    block_height = status.get("block_height")
    if status.get("confirmed") and block_height is not None:
        confirmations = tip_height - block_height + 1
    else:
        confirmations = 0

    print(f"=== Analiza transakcji ({network}) ===")
    print(f"TXID:               {tx['txid']}")
    print(f"Typ transakcji:     {'COINBASE (nagroda blokowa)' if is_coinbase else 'Standardowa'}")
    print(f"Liczba wejść:       {len(tx['vin'])}, liczba wyjść: {len(tx['vout'])}")

    if is_coinbase:
        scriptsig_hex = tx["vin"][0].get("scriptsig", "")
        decoded = bytes.fromhex(scriptsig_hex).decode("ascii", errors="replace") if scriptsig_hex else ""
        print("Suma wejść:         brak (transakcja coinbase – nowe monety + opłaty z bloku)")
        print(f"Suma wyjść:         {total_out / 1e8:.8f} BTC ({total_out} sat)")
        print("Opłata:             0.00000000 BTC (transakcja coinbase nie płaci opłaty)")
        print(f"Rozmiar wirtualny:  {vsize} vB (waga: {tx['weight']} WU)")
        print(f"Coinbase scriptsig: {decoded}")
    else:
        total_in = sum(vin["prevout"]["value"] for vin in tx["vin"])
        fee = total_in - total_out
        print(f"Suma wejść:         {total_in / 1e8:.8f} BTC ({total_in} sat)")
        print(f"Suma wyjść:         {total_out / 1e8:.8f} BTC ({total_out} sat)")
        print(f"Opłata:             {fee / 1e8:.8f} BTC ({fee} sat, {fee / vsize:.1f} sat/vB)")
        print(f"Rozmiar wirtualny:  {vsize} vB (waga: {tx['weight']} WU)")

    print(f"Blok transakcji:    {block_height if block_height is not None else 'niepotwierdzona (mempool)'}")
    print(f"Najnowszy blok:     {tip_height}")
    print(f"Potwierdzenia:      {confirmations}")

    print("\nWejścia:")
    for idx, vin in enumerate(tx["vin"]):
        if vin.get("is_coinbase") or vin.get("prevout") is None:
            print(f"  [{idx}] COINBASE (brak prevout)")
        else:
            prev = vin["prevout"]
            print(
                f"  [{idx}] typ={prev.get('scriptpubkey_type')} | "
                f"adres={prev.get('scriptpubkey_address')} | "
                f"kwota={prev['value']} sat | "
                f"źródło={vin['txid']}:{vin['vout']}"
            )

    print("\nWyjścia:")
    for idx, vout in enumerate(tx["vout"]):
        print(
            f"  [{idx}] typ={vout.get('scriptpubkey_type')} | "
            f"adres={vout.get('scriptpubkey_address')} | "
            f"kwota={vout['value']} sat ({vout['value'] / 1e8:.8f} BTC)"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analizator transakcji Bitcoin (mempool.space API)")
    parser.add_argument("txid", nargs="?", default=DEFAULT_TXID, help="Identyfikator transakcji (TXID)")
    parser.add_argument(
        "-n",
        "--network",
        default="mainnet",
        choices=list(NETWORKS.keys()),
        help="Sieć Bitcoin: mainnet, signet lub testnet4",
    )
    args = parser.parse_args()
    analyze_transaction(args.txid, args.network)
