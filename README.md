# spyke_tiger
spyke tiger

To run the tool


# Basic run
```bash
python3 spyke_tiger.py
```

# With virtual environment
``bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 spyke_tiger.py
```

# With Docker
```bash
docker build -t spyke-tiger .
docker run -p 5000:5000 spyke-tiger
```

# With Docker Compose
```bash
docker-compose up -d
```
