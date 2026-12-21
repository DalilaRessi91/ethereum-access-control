// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

struct Context {
    address msgSender;
}

interface IHost {
    function decodeCtx(bytes calldata ctx) external pure returns (Context memory);
    function isCtxValid(bytes calldata ctx) external view returns (bool);
}

contract SavingsApp {
    IHost public immutable host;
    mapping(address => uint256) public balances;

    constructor(IHost host_) {
        host = host_;
    }

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    // reached only through the host; the context says on whose behalf
    function withdraw(address payable to, uint256 amount, bytes calldata ctx) external {
        require(msg.sender == address(host), "only host");
        require(host.isCtxValid(ctx), "invalid ctx");
        Context memory c = host.decodeCtx(ctx);
        balances[c.msgSender] -= amount;
        to.transfer(amount);
    }
}
