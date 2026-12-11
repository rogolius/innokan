"""Validare complexitate parole cu zxcvbn."""
from zxcvbn import zxcvbn


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validează complexitatea parolei.
    
    Returnează (is_valid, message).
    Score 0-4: 0 = very weak, 1 = weak, 2 = reasonable, 3 = strong, 4 = very strong.
    Pragul minim recomandat: 2 (reasonable).
    """
    result = zxcvbn(password)
    score = result["score"]
    
    if score < 2:
        feedback = result.get("feedback", {})
        warning = feedback.get("warning", "")
        suggestions = feedback.get("suggestions", [])
        
        msg = "Parolă prea slabă."
        if warning:
            msg += f" {warning}"
        if suggestions:
            msg += f" Sugestii: {suggestions[0]}"
        
        return False, msg
    
    return True, "Parolă acceptabilă"


def check_password_breach(password: str) -> bool:
    """
    Verifică dacă parola apare în liste de parole scurse (opțional, necesită API extern).
    Pentru acum, returnează False (nu verificăm).
    """
    # TODO: Integrare cu HaveIBeenPwned API sau similar
    return False
