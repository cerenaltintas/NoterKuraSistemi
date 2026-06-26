import hmac
import hashlib

server_seed_prefix = "ae802ea6700bafecb4c0993189b5fb94f67bb8df797811654441012080ebfaf"
client_seed = "c681f4b42f830f72295631837b805117"
nonce = 1
pool_size = 50

for char in "0123456789abcdef":
    server_seed = server_seed_prefix + char
    message = f"{client_seed}{nonce}".encode('utf-8')
    key = server_seed.encode('utf-8')
    hmac_obj = hmac.new(key, message, hashlib.sha512)
    hash_hex = hmac_obj.hexdigest()
    hash_int = int(hash_hex, 16)
    idx = hash_int % pool_size
    print(f"Char: {char} -> idx: {idx}")
