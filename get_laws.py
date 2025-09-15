import faiss
import numpy as np
from openai import OpenAI
import os
import pickle
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("OPENAI_EMBED")
client = OpenAI(api_key=api_key)


# 读取txt文件
def load_txt(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
    return text


# 简单分块函数
def chunk_text(text, chunk_size=100, overlap=10):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


# 生成向量
def get_embedding(text):
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding


# 构建向量数据库
def build_faiss_index(chunks):
    dim = len(get_embedding(chunks[0]))
    index = faiss.IndexFlatL2(dim)
    vectors = [get_embedding(chunk) for chunk in chunks]
    index.add(np.array(vectors).astype("float32"))
    return index


# 保存索引和分块数据
def save_index_and_chunks(index, chunks, index_path="faiss_index.index", chunks_path="chunks.pkl"):
    # 保存FAISS索引
    faiss.write_index(index, index_path)
    # 保存分块数据（使用pickle）
    with open(chunks_path, "wb") as f:
        pickle.dump(chunks, f)
    print(f"索引已保存至 {index_path}")
    print(f"分块数据已保存至 {chunks_path}")


# 加载索引和分块数据
def load_index_and_chunks(index_path="faiss_index.index", chunks_path="chunks.pkl"):
    # 加载FAISS索引
    index = faiss.read_index(index_path)
    # 加载分块数据
    with open(chunks_path, "rb") as f:
        chunks = pickle.load(f)
    print(f"已从 {index_path} 加载索引")
    print(f"已从 {chunks_path} 加载分块数据")
    return index, chunks


# 检索函数
def search(query, index, chunks, top_k=3):
    query_vec = np.array([get_embedding(query)]).astype("float32")
    distances, indices = index.search(query_vec, top_k)
    results = [chunks[i] for i in indices[0]]
    return results


def search_with_local(query):
    top_k = 3
    try:
        # 确保top_k是整数且为正数
        top_k = int(top_k)
        if top_k <= 0:
            raise ValueError("top_k必须是正整数")

        index_path = "rag_materials/datasets/faiss_index.index"
        chunks_path = "rag_materials/datasets/chunks.pkl"
        index, chunks = load_index_and_chunks(index_path, chunks_path)

        # 确保有足够的分块数据
        if len(chunks) < top_k:
            print(f"警告: 分块数量少于请求的top_k，将返回所有{len(chunks)}个分块")
            top_k = len(chunks)

        query_vec = np.array([get_embedding(query)]).astype("float32")
        distances, indices = index.search(query_vec, top_k)

        # 验证索引是否为整数类型
        if not np.issubdtype(indices.dtype, np.integer):
            raise TypeError(f"索引应该是整数类型，实际是{indices.dtype}")

        results = []
        for i in indices[0]:
            # 确保索引是整数且在有效范围内
            i_int = int(i)
            if 0 <= i_int < len(chunks):
                results.append(chunks[i_int])
            else:
                print(f"警告: 无效的索引 {i_int}，已跳过")

        return '\n\n'.join(results)
    except Exception as e:
        print(f"搜索过程中出错: {str(e)}")
        return "搜索过程中出错，请跳过这一步"


if __name__ == "__main__":
    # 检查是否已有保存的索引和分块数据
    index_path = "rag_materials/datasets/faiss_index.index"
    chunks_path = "rag_materials/datasets/chunks.pkl"

    if os.path.exists(index_path) and os.path.exists(chunks_path):
        print('FOUND LOCAL FAISS!')
        # 加载已有的索引和分块数据
        index, chunks = load_index_and_chunks(index_path, chunks_path)
    else:
        print("GENERATING FAISS...")
        # 1. 读取文档并切分
        text = load_txt("rag_materials/styles.txt")
        chunks = chunk_text(text)

        # 2. 构建索引
        index = build_faiss_index(chunks)

        # 3. 保存索引和分块数据
        save_index_and_chunks(index, chunks, index_path, chunks_path)

    # 4. 查询示例
    query = ("Vaporfly 4 Proto")
    results = search(query, index, chunks)

    print("\n检索结果：")
    for r in results:
        print("-" * 30)
        print(r)
