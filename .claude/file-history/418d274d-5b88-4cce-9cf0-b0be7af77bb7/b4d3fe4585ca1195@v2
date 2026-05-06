"""CAD-Recode v1.5 model — adapted from demo.ipynb for transformers 5.x."""
import torch
import torch.nn as nn
from transformers import Qwen2ForCausalLM
from transformers.modeling_outputs import CausalLMOutputWithPast


class FourierPointEncoder(nn.Module):
    def __init__(self, hidden_size: int):
        super().__init__()
        frequencies = 2.0 ** torch.arange(8, dtype=torch.float32)
        self.register_buffer("frequencies", frequencies, persistent=False)
        # projection kept in float32 (matches checkpoint dtype)
        self.projection = nn.Linear(51, hidden_size)

    def forward(self, points: torch.Tensor) -> torch.Tensor:
        freq = self.frequencies.to(points.dtype)
        x = (points.unsqueeze(-1) * freq).view(*points.shape[:-1], -1)
        x = torch.cat((points, x.sin(), x.cos()), dim=-1)  # (B, N, 51)
        return self.projection(x.to(self.projection.weight.dtype))


class CADRecode(Qwen2ForCausalLM):
    """Qwen2ForCausalLM + Fourier point cloud encoder."""

    _tied_weights_keys = {"lm_head.weight": "model.embed_tokens.weight"}

    def __init__(self, config):
        # Use full parent init so tied weights / all_tied_weights_keys are set correctly
        super().__init__(config)
        # Add point encoder in fp32 (as in original checkpoint)
        prev_dtype = torch.get_default_dtype()
        torch.set_default_dtype(torch.float32)
        self.point_encoder = FourierPointEncoder(config.hidden_size)
        torch.set_default_dtype(prev_dtype)

    def forward(
        self,
        input_ids=None,
        attention_mask=None,
        point_cloud=None,
        position_ids=None,
        past_key_values=None,
        inputs_embeds=None,
        labels=None,
        use_cache=None,
        output_attentions=None,
        output_hidden_states=None,
        return_dict=None,
        **kwargs,
    ):
        # On the first forward call (no cached kv), inject point embeddings
        if past_key_values is None or (
            hasattr(past_key_values, "get_seq_length")
            and past_key_values.get_seq_length() == 0
        ):
            if point_cloud is not None and attention_mask is not None:
                assert inputs_embeds is None
                inputs_embeds = self.model.embed_tokens(input_ids)
                point_embeds = self.point_encoder(point_cloud).to(inputs_embeds.dtype)
                mask = attention_mask == -1
                inputs_embeds[mask] = point_embeds.reshape(-1, point_embeds.shape[2])
                attention_mask = attention_mask.clone()
                attention_mask[mask] = 1
                input_ids = None
                position_ids = None

        return super().forward(
            input_ids=input_ids,
            attention_mask=attention_mask,
            position_ids=position_ids,
            past_key_values=past_key_values,
            inputs_embeds=inputs_embeds,
            labels=labels,
            use_cache=use_cache,
            output_attentions=output_attentions,
            output_hidden_states=output_hidden_states,
            return_dict=return_dict,
            **kwargs,
        )

    def prepare_inputs_for_generation(self, *args, **kwargs):
        model_inputs = super().prepare_inputs_for_generation(*args, **kwargs)
        model_inputs["point_cloud"] = kwargs.get("point_cloud")
        return model_inputs
