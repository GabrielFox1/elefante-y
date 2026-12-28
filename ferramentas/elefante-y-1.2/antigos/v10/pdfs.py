"""O leitor v10 pede o modulo pdfs. Usa o atual, duas pastas acima: para LER banco antigo ele nao abre nenhum PDF."""
import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'pdfs.py')
_s = importlib.util.spec_from_file_location('pdfs', _p); _m = importlib.util.module_from_spec(_s); sys.modules['pdfs'] = _m; _s.loader.exec_module(_m)
