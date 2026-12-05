from search import search_prompt

EXIT_COMMANDS = {"sair", "exit", "quit"}


def main():
    chain = search_prompt()

    if not chain:
        print("Não foi possível iniciar o chat. Verifique os erros de inicialização.")
        return

    print("Faça sua pergunta (digite 'sair' para encerrar):\n")

    while True:
        try:
            question = input("PERGUNTA: ").strip()
        except (KeyboardInterrupt, EOFError):
            # Ctrl+C ou Ctrl+D encerram o chat sem stack trace.
            print("\nEncerrando o chat.")
            break

        if not question:
            continue
        if question.lower() in EXIT_COMMANDS:
            print("Encerrando o chat.")
            break

        try:
            answer = chain.invoke(question)
        except KeyboardInterrupt:
            print("\nPergunta cancelada.\n")
            continue
        except Exception as e:
            # Falha de rede/API/banco não derruba o chat: o usuário pode tentar de novo.
            print(f"Erro ao processar a pergunta: {e}\n")
            continue

        print(f"RESPOSTA: {answer}\n")
        print("---\n")


if __name__ == "__main__":
    main()
