from library_management.service.security import hash_password, verify_password

def test_password_hash_is_not_plaintext_and_verifies():
    encoded=hash_password('correct horse battery staple')
    assert encoded!='correct horse battery staple'
    assert verify_password('correct horse battery staple',encoded)
    assert not verify_password('wrong password',encoded)

def test_malformed_password_hash_is_rejected_safely():
    assert not verify_password('anything', 'not-a-valid-hash')
    assert not verify_password('anything', 'pbkdf2_sha256$999999999$00$00')
    assert not verify_password('anything', 'unknown$310000$' + '00' * 16 + '$' + '00' * 32)
