from transformers import AutoTokenizer, AutoModelForCausalLM
from torch.distributed.fsdp import fully_shard, FSDPModule
import torch
import time
import os

model_name = "meta-llama/Llama-3.2-3B"
tokenizer = AutoTokenizer.from_pretrained(model_name,token=os.environ["HUGGINGFACEHUB_API_TOKEN"])
tokenizer.pad_token = tokenizer.eos_token
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    torch_dtype="auto",
    token=os.environ["HUGGINGFACEHUB_API_TOKEN"]
)

for layer in model.model.layers:
    fully_shard(layer)
fully_shard(model)

from datasets import Dataset, load_dataset
from transformers import DataCollatorWithPadding
from torch.utils.data import DataLoader
import torch.distributed as dist

dataset = load_dataset("cornell-movie-review-data/rotten_tomatoes")

def tokenize(a):
    #return tokenizer(a["text"], truncation=True)    
    return tokenizer(a["text"], truncation=True, padding="max_length", max_length=64)    

b = dataset.map(tokenize, batched=True, remove_columns=["text", "label"])

from transformers import DataCollatorForLanguageModeling
from torch.nn.parallel import DistributedDataParallel as DDP

data_collator = DataCollatorForLanguageModeling(
    tokenizer=tokenizer,
    mlm=False
)
#dist.init_process_group("nccl")

from torch.utils.data.distributed import DistributedSampler

sampler = DistributedSampler(
    b["train"],
    shuffle=True
)

train_dataloader = DataLoader(
    b["train"], 
    sampler=sampler,
    batch_size=32,
    collate_fn=data_collator,
)


#optimizer = torch.optim.AdamW(
    #model.parameters(),
    #lr=1e-5
#)

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=1e-5
)


rank = dist.get_rank()

device = torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu")

model.to(device)
#model = DDP(model)

meas_tokens = 0
meas_start_time = 0

start_time = time.time()

for i, batch in enumerate(train_dataloader):
    
    if i == 1:
        meas_start_time = time.time()
        meas_tokens = 0
    if i == 10:
        meas_end_time = time.time()
        break
    #batch = {k: v for k, v in batch.items()}
    batch = {k: v.to(device) for k, v in batch.items()}
    start = time.time()
    outputs = model(**batch)
    torch.cuda.synchronize()
    forward_time = time.time()

    loss = outputs.loss
    logits = outputs.logits

    loss.backward()
    torch.cuda.synchronize()
    backward_time = time.time()

    optimizer.step()
    optimizer.zero_grad()
    torch.cuda.synchronize()
    step = time.time()
    if dist.get_rank() == 0:
        print("Loss:", loss.item())
        print("Iteration ", i, "\tTime elapsed:", time.time() - start_time)
        #print(
        #    "rank",
        #    dist.get_rank(),
        #    "batch size",
        #    batch["input_ids"].shape,
        #)
        print(
            "forward",
            forward_time-start,
            "backward",
            backward_time-forward_time,
            "step",
            step-backward_time,
        )
    tokens = batch["input_ids"].numel()

    throughput = (
        tokens * dist.get_world_size()
    ) / (step - start)
    
    meas_tokens += tokens * dist.get_world_size()

    if dist.get_rank() == 0:
        print("Tokens processed by this rank:", tokens)
        print("Tokens processed total:", tokens * dist.get_world_size())
        print("Throughput:", throughput)

if dist.get_rank() == 0:
    print("Total Tokens processed:", meas_tokens)
    throughput = meas_tokens / (meas_end_time - meas_start_time)
    print("Throughput:", throughput)

dist.destroy_process_group()
