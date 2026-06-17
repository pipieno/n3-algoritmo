"""Alunos de exemplo, cada um condizente com um criterio do sistema."""

ALUNOS_EXEMPLO = [
    # Dificuldade de visao alta -> deve ir para a frente.
    {"nome": "Ana", "altura": 4, "visao": 10, "cadeirante": False, "autista": False,
     "preferencia": "frente", "amigos": ["Bruno"], "conflitos": []},
    {"nome": "Bruno", "altura": 3, "visao": 8, "cadeirante": False, "autista": False,
     "preferencia": "frente", "amigos": ["Ana"], "conflitos": []},

    # Alunos altos -> devem ir para o fundo.
    {"nome": "Carlos", "altura": 10, "visao": 2, "cadeirante": False, "autista": False,
     "preferencia": "fundo", "amigos": [], "conflitos": ["Diana"]},
    {"nome": "Diana", "altura": 9, "visao": 3, "cadeirante": False, "autista": False,
     "preferencia": "fundo", "amigos": [], "conflitos": ["Carlos"]},

    # Cadeirante -> assento de corredor (acessivel).
    {"nome": "Eduardo", "altura": 5, "visao": 4, "cadeirante": True, "autista": False,
     "preferencia": "indiferente", "amigos": [], "conflitos": []},

    # Autista -> canto/lateral, ambiente mais calmo.
    {"nome": "Fernanda", "altura": 5, "visao": 5, "cadeirante": False, "autista": True,
     "preferencia": "indiferente", "amigos": [], "conflitos": []},

    # Caso combinado: autista + baixa visao.
    {"nome": "Gabriel", "altura": 4, "visao": 9, "cadeirante": False, "autista": True,
     "preferencia": "frente", "amigos": [], "conflitos": []},

    # Alunos "neutros" com preferencias e amizades.
    {"nome": "Helena", "altura": 6, "visao": 5, "cadeirante": False, "autista": False,
     "preferencia": "meio", "amigos": ["Igor"], "conflitos": []},
    {"nome": "Igor", "altura": 5, "visao": 4, "cadeirante": False, "autista": False,
     "preferencia": "meio", "amigos": ["Helena"], "conflitos": []},
    {"nome": "Julia", "altura": 7, "visao": 3, "cadeirante": False, "autista": False,
     "preferencia": "fundo", "amigos": [], "conflitos": []},
    {"nome": "Lucas", "altura": 6, "visao": 6, "cadeirante": False, "autista": False,
     "preferencia": "indiferente", "amigos": [], "conflitos": []},
    {"nome": "Mariana", "altura": 4, "visao": 7, "cadeirante": False, "autista": False,
     "preferencia": "frente", "amigos": [], "conflitos": []},
]
