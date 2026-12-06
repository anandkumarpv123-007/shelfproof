"""One image API diagnostic. Credentials are not saved."""
import getpass,sys
from benchmark import generate,questions,render
from providers import call_model,normalize_gemini_model

def main():
    print('ShelfProof diagnostic: one image request; provider charges may apply.')
    model=normalize_gemini_model(input('Model ID [gemini-2.5-flash]: ').strip() or 'gemini-2.5-flash')
    key=getpass.getpass('Paste Gemini API key (hidden): ').strip()
    scene=generate(104)[0]
    try:
        result=call_model('gemini',model,key,{'questions':questions(scene)},render(scene))
        print('SUCCESS: model accepted image input.')
        print('Parsed answers:',result['answers'])
        if result['parse_error']:print('Invalid JSON. Raw answer:',result['raw'][:1200])
        print('Run the dashboard evaluation to save benchmark evidence.')
    except Exception as exc:
        print('DIAGNOSTIC:',str(exc).replace(key,'[REDACTED]') if key else str(exc));return 1
    finally:key=None
    return 0
if __name__=='__main__':sys.exit(main())
