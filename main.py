from engine import Engine

def main():
    participants = ["Marco", "Giulia", "Luca", "Sofia"]
    engine = Engine(participants, L=4, seed=42)
    grids = engine.run_pipeline()
    engine.print_output(grids)

if __name__ == "__main__":
    main()
