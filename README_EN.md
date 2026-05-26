# bigtools

English | [中文](README.md)

A Python toolbox that provides practical functions, classes, and a set of commonly used preset variables. It makes common operations easier to call and helps reduce repeated project code.

## Features

- File reading and writing
- JSON and YAML processing
- Hash generation
- Path utilities
- Logging and print helpers
- Common request headers and Content-Type presets
- Chinese word segmentation, keyword extraction, and text processing
- TF-IDF and BM25 similarity retrieval
- MongoDB, Redis, Elasticsearch, and other database utilities
- Async file, JSON, text processing, and database operations

## Documentation

For the complete API documentation, see [api.md](api.md).

## Requirements

Python >= 3.9

## Installation

```bash
pip install bigtools
```

## Usage

### Import methods

Each function, class, and variable supports two import methods. Choose the one that fits your needs:

```python
# Method 1: simple and direct (recommended)
from bigtools import generate_hash_value

# Method 2: explicit package path
from bigtools.hash_tools import generate_hash_value
```

## Using Functions Or Classes

### Example: Generate A Hash Value

```python
from bigtools import generate_hash_value
# or
# from bigtools.hash_tools import generate_hash_value

# md5 is used by default. sha1, sha256, and others are also available.
hash_value = generate_hash_value('python toolbox')
print(hash_value)
```

### Example: File Operations

```python
from bigtools import save_file, load_file

# Save a file
save_file('example.txt', 'file content')

# Load a file
content = load_file('example.txt')
print(content)
```

### Example: JSON Operations

```python
from bigtools import save_json_data, load_json_data

# Save JSON data
data = {'name': 'bigtools', 'version': '1.4.6'}
save_json_data(data, 'data.json')

# Load JSON data
loaded_data = load_json_data('data.json')
print(loaded_data)
```

## Using Variables

### Using `headers`

```python
from bigtools import headers
# or
# from bigtools.default_data import headers

import requests
url = 'https://example.com'
response = requests.get(url=url, headers=headers)
print(response)
```

### Using `ContentType`

Names that start with an uppercase letter are classes. These classes contain assigned variables that can be accessed with `.`.

```python
from bigtools import ContentType
# or
# from bigtools.default_data import ContentType

# Send a POST request
import requests
url = 'https://example.com/api'
data = {'key': 'value'}
response = requests.post(
    url=url,
    data=data,
    headers=ContentType.app_json_headers
)
print(response)
```

## Async Usage

bigtools provides many asynchronous functions for async programming scenarios.

### Async File Operations

```python
import asyncio
from bigtools import save_file_async, load_file_async

async def main():
    # Save a file asynchronously
    await save_file_async('example.txt', 'file content')

    # Load a file asynchronously
    content = await load_file_async('example.txt')
    print(content)

asyncio.run(main())
```

### Async JSON Operations

```python
import asyncio
from bigtools import save_json_data_async, load_json_data_async

async def main():
    # Save JSON data asynchronously
    data = {'name': 'bigtools', 'version': '1.4.6'}
    await save_json_data_async(data, 'data.json')

    # Load JSON data asynchronously
    loaded_data = await load_json_data_async('data.json')
    print(loaded_data)

asyncio.run(main())
```

### Async Text Processing

```python
import asyncio
from bigtools import get_keywords_from_text_async

async def main():
    text = 'This is a text for testing'
    keywords = await get_keywords_from_text_async(text)
    print(keywords)

asyncio.run(main())
```

### Async Similarity Calculation

```python
import asyncio
from bigtools import TfidfChineseRetrieverAsync, calculate_chinese_tfidf_similarity_async

async def main():
    # Create an async TF-IDF retriever
    documents = ['content of document 1', 'content of document 2', 'content of document 3']
    retriever = await TfidfChineseRetrieverAsync.create(documents)

    # Calculate similarities
    query = 'query content'
    similarities = await retriever.query_topk(query, top_k=2)
    print(similarities)

asyncio.run(main())
```

### Async Database Operations

```python
import asyncio
from bigtools import async_mongo_client, AsyncElasticsearchClient

async def main():
    # Async MongoDB client
    mongo = async_mongo_client(host='localhost', port=27017)
    db = mongo['mydb']
    collection = db['mycollection']

    # Async Elasticsearch client
    es = AsyncElasticsearchClient(hosts=['localhost:9200'])
    # Use es for async operations...

asyncio.run(main())
```

## License

Apache-2.0
