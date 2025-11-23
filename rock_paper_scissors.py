import random
import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Initialize Gemini API
# IMPORTANT: Set your GEMINI_API_KEY environment variable
# e.g., export GEMINI_API_KEY="your-api-key-here"
# Or create a .env file with: GEMINI_API_KEY=your-api-key-here
# Get your API key from: https://makersuite.google.com/app/apikey

API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("Error: GEMINI_API_KEY environment variable must be set.")
    print("Please set it before running the game.")
    print("Get your API key from: https://makersuite.google.com/app/apikey")
    print("You can also create a .env file with: GEMINI_API_KEY=your-api-key-here")
    exit(1)

try:
    genai.configure(api_key=API_KEY)
    print("✓ Gemini API configured successfully!")
except Exception as e:
    print(f"Failed to configure Gemini API: {e}")
    print("Please check your API key and try again.")
    exit(1)


def get_player_choice():
    """Gets and validates the player's choice."""
    while True:
        choice = input("Choose Rock, Paper, or Scissors: ").lower()
        if choice in ["rock", "paper", "scissors"]:
            return choice
        else:
            print("Invalid choice. Please choose Rock, Paper, or Scissors.")


def determine_winner(player_choice, ai_choice):
    """Determines the winner of the round."""
    print(f"Player chose: {player_choice.capitalize()}")
    print(f"AI chose: {ai_choice.capitalize()}")
    
    if player_choice == ai_choice:
        return "It's a tie!"
    elif (
        (player_choice == "rock" and ai_choice == "scissors") or
        (player_choice == "paper" and ai_choice == "rock") or
        (player_choice == "scissors" and ai_choice == "paper")
    ):
        return "You win!"
    else:
        return "AI wins!"


def get_ai_choice(model, player_history, patterns, mode):
    """
    Generates an AI choice using the Gemini model, either randomly or based on learned patterns.
    """
    moves = ["rock", "paper", "scissors"]
    prompt = ""

    if mode == "random":
        prompt = "You are playing Rock, Paper, Scissors. Choose one of 'rock', 'paper', or 'scissors'. Respond with only your choice and nothing else. Do not include any other text."
    
    elif mode == "learning":
        # First, try to predict player's next move based on patterns and counter it
        if player_history and len(player_history) >= 1:  # Ensure there's enough history to make a prediction
            last_player_move = player_history[-1]
            if last_player_move in patterns:
                possible_next_moves = patterns[last_player_move]
                
                if any(possible_next_moves.values()):  # If there's any recorded pattern
                    predicted_player_move = max(possible_next_moves, key=possible_next_moves.get)
                    
                    # AI chooses to beat the predicted move
                    if predicted_player_move == "rock":
                        return "paper"
                    elif predicted_player_move == "paper":
                        return "scissors"
                    else:  # predicted_player_move == "scissors"
                        return "rock"
        
        # If no strong learning pattern, or not enough history, ask Gemini for a strategic choice
        history_str = ", ".join(player_history[-5:])  # Last 5 moves
        prompt = (
            f"You are playing Rock, Paper, Scissors against a human. Their recent moves were: {history_str}. "
            f"Based on this history, try to predict their next move and choose your move to win. "
            "If you cannot predict, make a smart random choice. Respond with only 'rock', 'paper', or 'scissors'. Do not include any other text."
        )

    try:
        # Generate content using AI with configuration
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.9,
                "top_p": 1,
                "max_output_tokens": 50,
            }
        )
        
        # Extract text from response
        if hasattr(response, 'text') and response.text:
            ai_choice = response.text.strip().lower()
        elif response.candidates and len(response.candidates) > 0:
            ai_choice = response.candidates[0].content.parts[0].text.strip().lower()
        else:
            raise ValueError("No response text found")
        
        print(f"[AI Response: {ai_choice}]")  # Debug: Show AI's raw response
        
        # Clean up the response - sometimes Gemini adds extra text
        for move in moves:
            if move in ai_choice:
                return move
        
        if ai_choice in moves:
            return ai_choice
        else:
            print(f"AI returned an invalid choice: '{ai_choice}'. Falling back to random.")
            return random.choice(moves)
    except Exception as e:
        print(f"Error calling Gemini model: {e}. Falling back to random choice.")
        import traceback
        traceback.print_exc()
        return random.choice(moves)


def play_game():
    """Runs the Rock-Paper-Scissors game."""
    player_score = 0
    ai_score = 0
    rounds = 0
    player_history = []
    
    # Initialize patterns for all possible previous moves
    patterns = {
        "rock": {"rock": 0, "paper": 0, "scissors": 0},
        "paper": {"rock": 0, "paper": 0, "scissors": 0},
        "scissors": {"rock": 0, "paper": 0, "scissors": 0}
    }

    # Initialize Gemini Model
    print("Initializing Gemini model...")
    try:
        # Try different model names in order of preference
        model_names = ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-pro"]
        gemini_model = None
        
        for model_name in model_names:
            try:
                print(f"Trying model: {model_name}...")
                gemini_model = genai.GenerativeModel(model_name)
                # Test the model with a simple call
                test_response = gemini_model.generate_content("Say 'test'")
                print(f"✓ Successfully initialized {model_name}!")
                break
            except Exception as e:
                print(f"  {model_name} failed: {e}")
                continue
        
        if gemini_model is None:
            raise Exception("Could not initialize any Gemini model")
            
    except Exception as e:
        print(f"Failed to initialize Gemini model: {e}")
        print("Please ensure your API key is valid and the model is available.")
        exit(1)

    print("Welcome to Rock-Paper-Scissors!")
    
    while True:
        mode_input = input("Choose game mode: (1) Random AI or (2) Learning AI: ").lower()
        if mode_input in ["1", "random", "random ai"]:
            mode = "random"
            print("You chose Random AI.")
            break
        elif mode_input in ["2", "learning", "learning ai"]:
            mode = "learning"
            print("You chose Learning AI.")
            break
        else:
            print("Invalid mode. Please enter '1' for Random AI or '2' for Learning AI.")

    while True:
        rounds += 1
        print(f"\n--- Round {rounds} ---")
        
        player_choice = get_player_choice()

        # Update patterns based on the last player's choice IF there's a previous move
        if len(player_history) >= 1:
            last_player_move = player_history[-1]
            if last_player_move in patterns:
                patterns[last_player_move][player_choice] += 1
            # If for some reason last_player_move not in patterns (shouldn't happen with init)
            else:
                patterns[last_player_move] = {"rock": 0, "paper": 0, "scissors": 0}
                patterns[last_player_move][player_choice] += 1

        player_history.append(player_choice)  # Add current choice to history AFTER pattern update

        ai_choice = get_ai_choice(gemini_model, player_history, patterns, mode)

        result = determine_winner(player_choice, ai_choice)
        print(result)

        if "You win" in result:
            player_score += 1
        elif "AI wins" in result:
            ai_score += 1

        print(f"Score: Player {player_score} - AI {ai_score}")

        play_again = input("Play again? (yes/no): ").lower()
        if play_again != "yes":
            break

    print("\n--- Game Over ---")
    print(f"Final Score: Player {player_score} - AI {ai_score}")
    if player_score > ai_score:
        print("Congratulations! You won the game!")
    elif ai_score > player_score:
        print("AI won the game!")
    else:
        print("The game ended in a tie!")


if __name__ == "__main__":
    play_game()

